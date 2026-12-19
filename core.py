"""
core.py - the "brain" of StudyMind (no UI code here).

Pipeline (this is RAG = Retrieval-Augmented Generation):
  1. extract_pages()  : read the PDF, page by page
  2. chunk_pages()    : cut each page into small overlapping pieces (chunks)
  3. build_index()    : turn chunks into embeddings (numbers) via Gemini, store in ChromaDB
  4. retrieve()       : for a question, find the chunks with the closest meaning
  5. answer_question(): send ONLY those chunks + question to Gemini, with a strict prompt
"""
import json
import os
import re
import time
import uuid

from pypdf import PdfReader

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
EMBED_MODEL = os.getenv("EMBED_MODEL", "gemini-embedding-001")
NOT_FOUND = "Not found in your notes."

LANG_NOTE = {
    "English": "Write in clear, simple English.",
    "Hindi": "Write in simple Hindi (Devanagari script). Keep technical terms in English in brackets.",
    "Bengali": "Write in simple Bengali (Bengali script). Keep technical terms in English in brackets.",
}

_client = None


# ---------- 1. READ THE PDF ----------
def extract_pages(file):
    """Returns a list of (page_number, text). Page numbers start at 1."""
    reader = PdfReader(file)
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        pages.append((i, text))
    return pages


# ---------- 2. CHUNKING ----------
def chunk_pages(pages, words_per_chunk=180, overlap=30):
    """
    Split each page into chunks of ~180 words. Chunks overlap by 30 words so a
    sentence cut at the edge still appears whole in the next chunk.
    Every chunk remembers its page number -> this is what makes citations possible.
    """
    chunks = []
    step = words_per_chunk - overlap
    for page_num, text in pages:
        words = text.split()
        if not words:
            continue
        for start in range(0, len(words), step):
            piece = " ".join(words[start:start + words_per_chunk])
            chunks.append({"text": piece, "page": page_num})
            if start + words_per_chunk >= len(words):
                break
    return chunks


def full_text(pages, max_chars=50000):
    """All text with page markers, trimmed so it fits in one LLM prompt."""
    joined = "\n\n".join(f"[Page {n}]\n{t}" for n, t in pages if t)
    return joined[:max_chars]


# ---------- GEMINI CLIENT ----------
def configure_llm(api_key):
    global _client
    from google import genai
    _client = genai.Client(api_key=api_key)


def _with_retry(fn, tries=3):
    """Free-tier APIs sometimes say 'too many requests'. Wait a bit and retry."""
    for attempt in range(tries):
        try:
            return fn()
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(2 * (attempt + 1))


def embed_texts(texts, task_type):
    """Turn a list of texts into a list of embeddings (lists of numbers) using Gemini."""
    from google.genai import types
    vectors = []
    batch = 50
    for i in range(0, len(texts), batch):
        part = texts[i:i + batch]
        resp = _with_retry(lambda: _client.models.embed_content(
            model=EMBED_MODEL,
            contents=part,
            config=types.EmbedContentConfig(task_type=task_type),
        ))
        vectors.extend([e.values for e in resp.embeddings])
    return vectors


# ---------- 3. EMBED + STORE ----------
def build_index(chunks):
    """
    Each chunk becomes an embedding (a list of numbers that captures meaning).
    ChromaDB stores them so we can later search by meaning, not just keywords.
    """
    import chromadb  # imported here so the rest of the file loads fast

    client = chromadb.EphemeralClient()  # lives in memory, fresh for every session
    collection = client.create_collection(f"notes_{uuid.uuid4().hex[:8]}", embedding_function=None)
    batch = 100
    for i in range(0, len(chunks), batch):
        part = chunks[i:i + batch]
        texts = [c["text"] for c in part]
        collection.add(
            ids=[f"c{i + j}" for j in range(len(part))],
            documents=texts,
            embeddings=embed_texts(texts, "RETRIEVAL_DOCUMENT"),
            metadatas=[{"page": c["page"]} for c in part],
        )
    return collection


# ---------- 4. RETRIEVE ----------
def retrieve(collection, question, k=8):
    q_vec = embed_texts([question], "RETRIEVAL_QUERY")
    res = collection.query(query_embeddings=q_vec, n_results=min(k, collection.count()))
    docs = res["documents"][0]
    metas = res["metadatas"][0]
    return [{"text": d, "page": m["page"]} for d, m in zip(docs, metas)]


# ---------- 5. TALK TO GEMINI ----------
def call_llm(prompt, json_mode=False, temperature=0.2):
    from google.genai import types
    cfg = types.GenerateContentConfig(
        temperature=temperature,
        response_mime_type="application/json" if json_mode else None,
    )
    resp = _with_retry(lambda: _client.models.generate_content(
        model=MODEL_NAME, contents=prompt, config=cfg
    ))
    return resp.text


def parse_json(text):
    """LLMs sometimes wrap JSON in ```json fences. Strip them and parse."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"(\[.*\]|\{.*\})", text, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        raise


def answer_question(collection, question, language="English"):
    """The heart of the project: grounded answer + page citations."""
    hits = retrieve(collection, question)
    context = "\n\n".join(f"[Page {h['page']}] {h['text']}" for h in hits)
    prompt = f"""You are StudyMind, a study assistant.
Answer the question using ONLY the context below, which comes from the student's own notes.
RULES:
- Use the context to answer. You may combine, compare or reason over what the context says
  (for example: list the points, or pick what the notes emphasise most), but never add facts
  that are not in the context.
- If the question asks for the "most important" or "most crucial" part, answer based on what
  the notes emphasise, and say that this is based on the notes.
- Only if the context contains nothing relevant to the question, reply with exactly: {NOT_FOUND}
- Never use outside knowledge. Never guess.
- Be concise and easy to understand.
- {LANG_NOTE[language]}

CONTEXT:
{context}

QUESTION: {question}

ANSWER:"""
    answer = (call_llm(prompt) or "").strip()
    if answer.startswith(NOT_FOUND):
        return NOT_FOUND, []
    return answer, hits


def make_summary(pages, language="English"):
    prompt = f"""Summarise the student's notes below for quick exam revision.
Give: (1) a 3-line overview, (2) the key topics as short bullet points, (3) the most important definitions or formulas.
Use only the notes. {LANG_NOTE[language]}

NOTES:
{full_text(pages)}"""
    return call_llm(prompt, temperature=0.3)


def make_flashcards(pages, n=8, language="English"):
    prompt = f"""Create {n} flashcards from the notes below.
Return ONLY a JSON list like: [{{"front": "question or term", "back": "short answer"}}]
Use only the notes. {LANG_NOTE[language]}

NOTES:
{full_text(pages)}"""
    return parse_json(call_llm(prompt, json_mode=True, temperature=0.4))


def make_quiz(pages, n=5, language="English", focus_topics=None):
    focus = ""
    if focus_topics:
        focus = f"Focus mainly on these weak topics: {', '.join(focus_topics)}."
    prompt = f"""Create {n} multiple-choice questions from the notes below. {focus}
Return ONLY a JSON list. Each item must look exactly like:
{{"topic": "2-4 word topic name", "question": "...", "options": ["A text", "B text", "C text", "D text"], "answer_index": 0, "explanation": "one line why"}}
Rules: exactly 4 options, answer_index is 0-3, use only the notes. {LANG_NOTE[language]}

NOTES:
{full_text(pages)}"""
    return parse_json(call_llm(prompt, json_mode=True, temperature=0.5))
