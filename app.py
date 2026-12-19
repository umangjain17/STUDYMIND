"""
app.py - the Streamlit user interface for StudyMind.
Run with:  python -m streamlit run app.py
"""
import html
import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import core

load_dotenv()

st.set_page_config(page_title="StudyMind", page_icon="📚", layout="wide")

# ---------------------------------------------------------------- styling
CSS = """
<style>
.block-container {padding-top: 1.6rem; max-width: 1150px;}
#MainMenu, footer {visibility: hidden;}

/* hero */
.hero {
  background: radial-gradient(1200px 400px at 10% -10%, rgba(139,108,255,.35), transparent 60%),
              radial-gradient(900px 400px at 100% 0%, rgba(0,200,255,.22), transparent 55%),
              linear-gradient(135deg, #151a2e, #0f1424);
  border: 1px solid rgba(255,255,255,.08);
  border-radius: 22px; padding: 34px 38px; margin-bottom: 22px;
}
.hero h1 {
  font-size: 2.7rem; margin: 6px 0 4px 0; font-weight: 800; letter-spacing: -.5px;
  background: linear-gradient(90deg, #ffffff, #b9a8ff 55%, #6fe3ff);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.hero p {color: #aab0c6; font-size: 1.08rem; margin: 0; max-width: 720px;}
.badge {
  display: inline-block; padding: 4px 12px; margin: 0 6px 6px 0; border-radius: 999px;
  font-size: .78rem; font-weight: 600; color: #cfc5ff;
  background: rgba(139,108,255,.16); border: 1px solid rgba(139,108,255,.35);
}

/* cards */
.card {
  background: linear-gradient(180deg, #171d31, #121727);
  border: 1px solid rgba(255,255,255,.07); border-radius: 18px;
  padding: 22px; height: 100%;
}
.card h3 {margin: 6px 0 6px 0; font-size: 1.1rem; color: #fff;}
.card p {margin: 0; color: #9aa2bb; font-size: .95rem; line-height: 1.45;}
.icon {font-size: 1.8rem;}
.step {
  display: flex; gap: 14px; align-items: flex-start; padding: 12px 0;
  border-bottom: 1px dashed rgba(255,255,255,.08);
}
.step:last-child {border-bottom: none;}
.step .n {
  min-width: 34px; height: 34px; border-radius: 50%; display: flex; align-items: center;
  justify-content: center; font-weight: 700; color: #fff;
  background: linear-gradient(135deg, #8B6CFF, #4cc9ff);
}
.step b {color: #fff;} .step span {color: #9aa2bb;}

/* stat tiles */
.stat {
  background: #141929; border: 1px solid rgba(255,255,255,.07); border-radius: 14px;
  padding: 12px 14px; text-align: center;
}
.stat .v {font-size: 1.5rem; font-weight: 800; color: #fff;}
.stat .l {font-size: .75rem; color: #8f97b0; text-transform: uppercase; letter-spacing: .08em;}

/* source pills */
.pill {
  display: inline-block; padding: 3px 11px; margin: 4px 6px 0 0; border-radius: 999px;
  font-size: .78rem; font-weight: 600; color: #7fe3ff;
  background: rgba(76,201,255,.12); border: 1px solid rgba(76,201,255,.3);
}

/* flashcards */
.flip {perspective: 1000px; height: 170px; margin-bottom: 16px; cursor: pointer; outline: none;}
.flip-inner {
  position: relative; width: 100%; height: 100%; transition: transform .6s;
  transform-style: preserve-3d;
}
.flip:hover .flip-inner, .flip:focus .flip-inner {transform: rotateY(180deg);}
.flip-front, .flip-back {
  position: absolute; inset: 0; -webkit-backface-visibility: hidden; backface-visibility: hidden;
  border-radius: 16px; padding: 18px; display: flex; align-items: center;
  justify-content: center; text-align: center; overflow: auto; font-size: .98rem;
  border: 1px solid rgba(255,255,255,.09);
}
.flip-front {background: linear-gradient(135deg, #1b2140, #151a30); color: #fff; font-weight: 600;}
.flip-back {
  background: linear-gradient(135deg, #3a2a7a, #1f3a66); color: #f2f4ff;
  transform: rotateY(180deg);
}
.hint {color: #7d86a3; font-size: .85rem; margin-bottom: 10px;}

/* quiz feedback */
.fb {border-radius: 14px; padding: 14px 18px; margin: 10px 0; border: 1px solid;}
.fb.ok {background: rgba(46,204,113,.10); border-color: rgba(46,204,113,.45);}
.fb.bad {background: rgba(255,92,92,.10); border-color: rgba(255,92,92,.45);}
.fb .q {font-weight: 700; color: #fff; margin-bottom: 4px;}
.fb .a {color: #cfd5ea; font-size: .93rem;}
.score {
  font-size: 2.4rem; font-weight: 800; text-align: center; padding: 14px;
  background: linear-gradient(90deg, #8B6CFF, #4cc9ff);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}

/* widgets */
.stButton > button {
  border-radius: 12px; border: 1px solid rgba(139,108,255,.45); font-weight: 600;
  background: linear-gradient(180deg, #1c2240, #161b33); transition: all .15s;
}
.stButton > button:hover {
  border-color: #8B6CFF; transform: translateY(-1px);
  box-shadow: 0 6px 18px rgba(139,108,255,.25);
}
.stTabs [data-baseweb="tab-list"] {gap: 6px;}
.stTabs [data-baseweb="tab"] {
  border-radius: 12px 12px 0 0; padding: 10px 18px; background: #11162a;
}
.stTabs [aria-selected="true"] {background: #1c2240;}
[data-testid="stSidebar"] {border-right: 1px solid rgba(255,255,255,.06);}
.foot {text-align: center; color: #6c7492; font-size: .82rem; margin-top: 36px;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def esc(x):
    return html.escape(str(x))


# ---------------------------------------------------------------- api key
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

# ---------------------------------------------------------------- session state
defaults = {
    "pages": None, "collection": None, "file_id": None, "n_chunks": 0, "uploader_key": 0,
    "chat": [], "summary": None, "cards": None,
    "quiz": None, "quiz_version": 0, "last_result": None, "results": [],
}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("## 📚 StudyMind")
    st.caption("Your notes. Your answers. Zero guessing.")
    language = st.selectbox("🌐 Explain in", ["English", "Hindi", "Bengali"])
    uploaded = st.file_uploader(
        "Upload your notes (PDF)", type="pdf", key=f"uploader_{st.session_state.uploader_key}"
    )

if uploaded is not None:
    file_id = f"{uploaded.name}-{uploaded.size}"
    if st.session_state.file_id != file_id:  # new file -> rebuild everything
        with st.spinner("Reading and indexing your notes..."):
            pages = core.extract_pages(uploaded)
            chunks = core.chunk_pages(pages)
            if sum(len(t) for _, t in pages) < 50 or not chunks:
                st.sidebar.error("No readable text found. This may be a scanned PDF.")
                st.stop()
            st.session_state.update(
                pages=pages, collection=core.build_index(chunks), file_id=file_id,
                n_chunks=len(chunks), chat=[], summary=None, cards=None, quiz=None,
                last_result=None, results=[],
            )

if st.session_state.pages is not None:
    with st.sidebar:
        st.success("Notes ready")
        c1, c2 = st.columns(2)
        c1.markdown(
            f'<div class="stat"><div class="v">{len(st.session_state.pages)}</div><div class="l">Pages</div></div>',
            unsafe_allow_html=True)
        c2.markdown(
            f'<div class="stat"><div class="v">{st.session_state.n_chunks}</div><div class="l">Chunks</div></div>',
            unsafe_allow_html=True)
        st.write("")
        if st.button("🔄 Start over", width="stretch"):
            keep = st.session_state.uploader_key + 1
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.session_state.uploader_key = keep
            st.rerun()

# ---------------------------------------------------------------- hero
st.markdown(
    """
<div class="hero">
  <span class="badge">RAG</span><span class="badge">Gemini</span>
  <span class="badge">Page citations</span><span class="badge">Hindi · Bengali · English</span>
  <h1>StudyMind</h1>
  <p>An AI study partner that answers <b>only from your own notes</b>, shows the exact page,
  and turns them into summaries, flashcards and quizzes that target your weak spots.</p>
</div>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- empty state
if st.session_state.pages is None:
    a, b, c = st.columns(3)
    a.markdown('<div class="card"><div class="icon">🔎</div><h3>Trustworthy answers</h3>'
               '<p>Every answer comes from your notes with page numbers. '
               'If it is not there, StudyMind says so instead of guessing.</p></div>',
               unsafe_allow_html=True)
    b.markdown('<div class="card"><div class="icon">🧠</div><h3>Active revision</h3>'
               '<p>Auto-generated summaries, flip flashcards and practice quizzes '
               'built from your own material.</p></div>', unsafe_allow_html=True)
    c.markdown('<div class="card"><div class="icon">📈</div><h3>Finds weak spots</h3>'
               '<p>Tracks quiz mistakes by topic and builds targeted practice '
               'for what you actually need.</p></div>', unsafe_allow_html=True)
    st.write("")
    st.markdown(
        """
<div class="card">
  <h3>How to start</h3>
  <div class="step"><div class="n">1</div><div><b>Upload your PDF notes</b><br><span>Use the sidebar on the left.</span></div></div>
  <div class="step"><div class="n">2</div><div><b>Ask, summarise or take a quiz</b><br><span>Pick a tab. Choose English, Hindi or Bengali.</span></div></div>
  <div class="step"><div class="n">3</div><div><b>Practise your weak topics</b><br><span>The Progress tab shows where to focus.</span></div></div>
</div>
""",
        unsafe_allow_html=True,
    )
    st.markdown('<div class="foot">Built for DevSprint 2027 · IBM User Group Jalandhar</div>',
                unsafe_allow_html=True)
    st.stop()

tab_chat, tab_sum, tab_cards, tab_quiz, tab_prog = st.tabs(
    ["💬 Ask", "📝 Summary", "🃏 Flashcards", "🧪 Quiz", "📈 Progress"]
)

# ---------------------------------------------------------------- chat
with tab_chat:
    st.caption("Answers come only from your notes, with page numbers. If it's not there, it says so.")
    if not st.session_state.chat:
        st.markdown("**Try one of these:**")
        s1, s2, s3 = st.columns(3)
        if s1.button("What are the key points?", width="stretch"):
            st.session_state.queued = "What are the key points in these notes?"
        if s2.button("List the important terms", width="stretch"):
            st.session_state.queued = "List the important terms or definitions in these notes."
        if s3.button("What should I focus on?", width="stretch"):
            st.session_state.queued = "What is the most important part of these notes?"

    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            if msg.get("sources"):
                pills = "".join(f'<span class="pill">Page {p}</span>' for p in msg["sources"])
                st.markdown(pills, unsafe_allow_html=True)
                with st.expander("View source passages"):
                    for h in msg.get("hits", []):
                        st.markdown(f"**Page {h['page']}**")
                        st.caption(h["text"])

    question = st.chat_input("Ask something from your notes...") or st.session_state.pop("queued", None)
    if question:
        st.session_state.chat.append({"role": "user", "content": question})
        try:
            with st.spinner("Searching your notes..."):
                answer, hits = core.answer_question(st.session_state.collection, question, language)
            st.session_state.chat.append({
                "role": "assistant", "content": answer,
                "sources": sorted({h["page"] for h in hits}), "hits": hits,
            })
        except Exception as e:
            st.session_state.chat.append({"role": "assistant", "content": f"Error: {e}"})
        st.rerun()

# ---------------------------------------------------------------- summary
with tab_sum:
    if st.button("✨ Generate summary"):
        with st.spinner("Summarising..."):
            try:
                st.session_state.summary = core.make_summary(st.session_state.pages, language)
            except Exception as e:
                st.error(f"Error: {e}")
    if st.session_state.summary:
        with st.container(border=True):
            st.markdown(st.session_state.summary)
    else:
        st.info("Click the button to get a quick exam-revision summary of your notes.")

# ---------------------------------------------------------------- flashcards
with tab_cards:
    if st.button("🃏 Generate flashcards"):
        with st.spinner("Making flashcards..."):
            try:
                st.session_state.cards = core.make_flashcards(st.session_state.pages, language=language)
            except Exception as e:
                st.error(f"Error: {e}")
    cards = st.session_state.cards or []
    if cards:
        st.markdown('<div class="hint">Hover (or tap) a card to flip it.</div>', unsafe_allow_html=True)
        cols = st.columns(2)
        for i, card in enumerate(cards):
            cols[i % 2].markdown(
                f'<div class="flip" tabindex="0"><div class="flip-inner">'
                f'<div class="flip-front">{esc(card.get("front", ""))}</div>'
                f'<div class="flip-back">{esc(card.get("back", ""))}</div>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
    else:
        st.info("Generate flashcards to revise key terms and ideas.")


# ---------------------------------------------------------------- quiz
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
    q1, q2 = st.columns(2)
    if q1.button("🧪 New quiz", width="stretch"):
        new_quiz()
    weak = weak_topics()
    if q2.button("🎯 Practice my weak topics", disabled=not weak, width="stretch"):
        new_quiz(focus=weak)
    if weak:
        st.markdown("Weak topics so far: " + "".join(f'<span class="pill">{esc(t)}</span>' for t in weak),
                    unsafe_allow_html=True)

    quiz = st.session_state.quiz
    if quiz:
        with st.form(f"quiz_form_{st.session_state.quiz_version}"):
            answers = []
            for i, q in enumerate(quiz):
                answers.append(st.radio(
                    f"Q{i + 1}. {q['question']}", q["options"], index=None,
                    key=f"q{st.session_state.quiz_version}_{i}",
                ))
            submitted = st.form_submit_button("Submit answers", width="stretch")
        if submitted:
            score, rows = 0, []
            for q, a in zip(quiz, answers):
                correct = a is not None and q["options"].index(a) == q["answer_index"]
                score += int(correct)
                rows.append({"topic": q.get("topic", "General"), "correct": int(correct)})
            st.session_state.results.extend(rows)
            st.session_state.last_result = {"score": score, "total": len(quiz), "answers": answers}
        res = st.session_state.last_result
        if res:
            st.markdown(f'<div class="score">{res["score"]} / {res["total"]}</div>', unsafe_allow_html=True)
            for i, (q, a) in enumerate(zip(quiz, res["answers"]), start=1):
                right = q["options"][q["answer_index"]]
                ok = a == right
                st.markdown(
                    f'<div class="fb {"ok" if ok else "bad"}">'
                    f'<div class="q">{"✅" if ok else "❌"} Q{i}. {esc(q["question"])}</div>'
                    f'<div class="a">Your answer: {esc(a) if a else "not answered"}<br>'
                    f'Correct: <b>{esc(right)}</b><br>{esc(q.get("explanation", ""))}</div></div>',
                    unsafe_allow_html=True,
                )
    else:
        st.info("Start a quiz. After a few rounds, StudyMind finds your weak topics.")

# ---------------------------------------------------------------- progress
with tab_prog:
    if not st.session_state.results:
        st.info("Take a quiz to see your progress here.")
    else:
        df = pd.DataFrame(st.session_state.results)
        by_topic = (df.groupby("topic")["correct"].mean() * 100).round(0)
        m1, m2, m3 = st.columns(3)
        m1.metric("Questions answered", len(df))
        m2.metric("Overall accuracy", f"{df['correct'].mean() * 100:.0f}%")
        m3.metric("Weakest topic", by_topic.idxmin(), f"{by_topic.min():.0f}%")
        st.subheader("Accuracy by topic (%)")
        st.bar_chart(by_topic, color="#8B6CFF")
        table = by_topic.reset_index()
        table.columns = ["Topic", "Accuracy %"]
        st.dataframe(table.sort_values("Accuracy %"), hide_index=True, width="stretch")

st.markdown('<div class="foot">StudyMind · answers grounded in your notes · built for DevSprint 2027</div>',
            unsafe_allow_html=True)
