"""
app.py - the Streamlit user interface for StudyMind.
Run with:  python -m streamlit run app.py
"""
import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import core

load_dotenv()

st.set_page_config(page_title="StudyMind", page_icon="📚", layout="wide")


def get_api_key():
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    try:  # used when deployed on Streamlit Community Cloud
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return None


api_key = get_api_key()
if not api_key:
    st.error("GEMINI_API_KEY not found. Put it in your .env file (see README) and restart.")
    st.stop()
core.configure_llm(api_key)

# ---------- session state (the app's memory between clicks) ----------
defaults = {
    "pages": None, "collection": None, "file_id": None,
    "chat": [], "summary": None, "cards": None,
    "quiz": None, "quiz_version": 0, "last_result": None, "results": [],
}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)

# ---------- sidebar ----------
with st.sidebar:
    st.title("📚 StudyMind")
    st.caption("AI study assistant that answers only from YOUR notes.")
    language = st.selectbox("Explain in", ["English", "Hindi", "Bengali"])
    uploaded = st.file_uploader("Upload your notes (PDF)", type="pdf")

if uploaded is not None:
    file_id = f"{uploaded.name}-{uploaded.size}"
    if st.session_state.file_id != file_id:  # new file -> rebuild everything
        with st.spinner("Reading and indexing your notes (first time can take a minute)..."):
            pages = core.extract_pages(uploaded)
            chunks = core.chunk_pages(pages)
            if sum(len(t) for _, t in pages) < 50 or not chunks:
                st.sidebar.error("No readable text found. This may be a scanned PDF.")
                st.stop()
            st.session_state.update(
                pages=pages, collection=core.build_index(chunks), file_id=file_id,
                chat=[], summary=None, cards=None, quiz=None, last_result=None, results=[],
            )
        st.sidebar.success(f"Ready: {len(pages)} pages, {len(chunks)} chunks")

if st.session_state.pages is None:
    st.header("Welcome 👋")
    st.write("Upload a PDF of your notes in the sidebar to begin.")
    st.stop()

tab_chat, tab_sum, tab_cards, tab_quiz, tab_prog = st.tabs(
    ["💬 Ask", "📝 Summary", "🃏 Flashcards", "🧪 Quiz", "📈 Progress"]
)

# ---------- chat ----------
with tab_chat:
    st.caption("Answers come only from your notes, with page numbers. If it's not there, it says so.")
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            if msg.get("sources"):
                st.caption("Sources: pages " + ", ".join(str(p) for p in msg["sources"]))
    question = st.chat_input("Ask something from your notes...")
    if question:
        st.session_state.chat.append({"role": "user", "content": question})
        try:
            answer, hits = core.answer_question(st.session_state.collection, question, language)
            pages_used = sorted({h["page"] for h in hits})
            st.session_state.chat.append({"role": "assistant", "content": answer, "sources": pages_used})
        except Exception as e:
            st.session_state.chat.append({"role": "assistant", "content": f"Error: {e}"})
        st.rerun()

# ---------- summary ----------
with tab_sum:
    if st.button("Generate summary"):
        with st.spinner("Summarising..."):
            try:
                st.session_state.summary = core.make_summary(st.session_state.pages, language)
            except Exception as e:
                st.error(f"Error: {e}")
    if st.session_state.summary:
        st.markdown(st.session_state.summary)

# ---------- flashcards ----------
with tab_cards:
    if st.button("Generate flashcards"):
        with st.spinner("Making flashcards..."):
            try:
                st.session_state.cards = core.make_flashcards(st.session_state.pages, language=language)
            except Exception as e:
                st.error(f"Error: {e}")
    for i, card in enumerate(st.session_state.cards or [], start=1):
        with st.expander(f"Card {i}: {card.get('front', '')}"):
            st.write(card.get("back", ""))


# ---------- quiz ----------
def new_quiz(focus=None):
    with st.spinner("Writing your quiz..."):
        try:
            st.session_state.quiz = core.make_quiz(
                st.session_state.pages, language=language, focus_topics=focus
            )
            st.session_state.quiz_version += 1
            st.session_state.last_result = None
        except Exception as e:
            st.error(f"Error: {e}")


def weak_topics():
    if not st.session_state.results:
        return []
    df = pd.DataFrame(st.session_state.results)
    acc = df.groupby("topic")["correct"].mean()
    return list(acc[acc < 0.7].sort_values().index)


with tab_quiz:
    c1, c2 = st.columns(2)
    if c1.button("New quiz"):
        new_quiz()
    weak = weak_topics()
    if c2.button("Practice my weak topics", disabled=not weak):
        new_quiz(focus=weak)
    if weak:
        st.caption("Weak topics so far: " + ", ".join(weak))

    quiz = st.session_state.quiz
    if quiz:
        with st.form(f"quiz_form_{st.session_state.quiz_version}"):
            answers = []
            for i, q in enumerate(quiz):
                answers.append(st.radio(f"Q{i + 1}. {q['question']}", q["options"], index=None, key=f"q{st.session_state.quiz_version}_{i}"))
            submitted = st.form_submit_button("Submit answers")
        if submitted:
            score, rows = 0, []
            for q, a in zip(quiz, answers):
                correct = a is not None and q["options"].index(a) == q["answer_index"]
                score += int(correct)
                rows.append({"topic": q.get("topic", "General"), "correct": int(correct)})
            st.session_state.results.extend(rows)
            st.session_state.last_result = (score, len(quiz))
        if st.session_state.last_result:
            s, total = st.session_state.last_result
            st.success(f"Score: {s}/{total}")
            for i, q in enumerate(quiz, start=1):
                st.write(f"**Q{i}.** Correct answer: {q['options'][q['answer_index']]}")
                st.caption(q.get("explanation", ""))

# ---------- progress dashboard ----------
with tab_prog:
    if not st.session_state.results:
        st.info("Take a quiz to see your progress here.")
    else:
        df = pd.DataFrame(st.session_state.results)
        by_topic = (df.groupby("topic")["correct"].mean() * 100).round(0)
        st.subheader("Accuracy by topic (%)")
        st.bar_chart(by_topic)
        st.metric("Overall accuracy", f"{df['correct'].mean() * 100:.0f}%")
