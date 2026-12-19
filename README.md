# 📚 StudyMind

**An AI study assistant that answers only from your own notes, shows the exact page, and turns them into summaries, flashcards and quizzes that target your weak topics.**

🔗 **Live app:** https://studymind-edzgvnvvbgdextpnvjq3pt.streamlit.app/
🎥 **Demo video:** YOUTUBE_URL
🏆 Built for **DevSprint 2027 – National Online Hackathon** (IBM User Group Jalandhar) · Track: Artificial Intelligence & Generative AI

<img width="1915" height="1015" alt="home" src="https://github.com/user-attachments/assets/292ff52d-32bb-486d-aba3-18805b034893" />



---

## The problem
Students have hundreds of pages of notes and slides to revise before exams, and reading everything takes too long. General AI chatbots are not grounded in a student's own material and often make up answers, which is risky for exam preparation. Most students also revise what they already know instead of their weak areas, and most AI tools work best only in English.

## The solution
StudyMind lets a student upload their notes as a PDF and then:

- **Ask questions** and get answers taken only from the notes, with **page citations**. If the answer is not in the notes, it says *"Not found in your notes."* instead of guessing.
- **Generate a summary** for quick revision.
- **Practise with flashcards** (flip cards) and **quizzes** built from the notes.
- **Track weak topics:** quiz mistakes are grouped by topic and StudyMind builds a **targeted practice quiz** for them.
- **See progress** on a dashboard (accuracy by topic, overall accuracy, weakest topic).
- **Switch language:** explanations in **English, Hindi or Bengali**.

## Screenshots
| Ask with citations | Quiz feedback |
|---|---|
<img width="1917" height="1011" alt="ask" src="https://github.com/user-attachments/assets/41dd9015-b265-4726-b0c2-60a2e69316a7" />


| Flashcards | Progress dashboard |
|---|---|
<img width="1917" height="1015" alt="flashcards" src="https://github.com/user-attachments/assets/f609b94b-1cfe-4f7b-bfb1-facdc9ab4ca1" />


## How it works (RAG pipeline)

```
PDF upload
   │
   ▼
Extract text page by page (PyPDF)
   │
   ▼
Split into ~180-word chunks, each keeps its page number
   │
   ▼
Embed chunks with Gemini embeddings  ──►  store in ChromaDB
                                              │
Student question ──► embed ──► find the 8 most similar chunks
                                              │
                                              ▼
              Gemini answers using ONLY those chunks (strict prompt)
                                              │
                                              ▼
                       Answer + page citations (or "Not found")
```

The same pipeline powers the summary, flashcards and quizzes through different prompts. Quiz results are stored per session, grouped by topic, and used to generate weak-topic practice.

## What makes it different
1. **Grounded answers with page sources:** built to avoid hallucination in exam prep.
2. **Adaptive revision:** it learns which topics you get wrong and generates practice for exactly those.
3. **Multilingual:** Hindi and Bengali support for students across India.

## Tech stack
| Part | Tool |
|---|---|
| Frontend / app | Python, Streamlit (custom CSS theme) |
| PDF parsing | PyPDF |
| Embeddings | Google Gemini embeddings |
| Vector database | ChromaDB |
| LLM | Google Gemini API |
| Data / analytics | pandas |
| Hosting | Streamlit Community Cloud |
| Version control | GitHub |

## Run locally
```bash
git clone https://github.com/umangjain17/STUDYMIND.git
cd STUDYMIND
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```
Create a `.env` file containing your free Gemini API key (get one at aistudio.google.com):
```
GEMINI_API_KEY=your_key_here
```
Then start the app:
```bash
python -m streamlit run app.py
```

## Project structure
```
app.py            Streamlit interface (tabs, styling, quiz and progress logic)
core.py           RAG pipeline: parsing, chunking, embeddings, retrieval, prompts
list_models.py    Lists Gemini models available to your API key
requirements.txt  Python dependencies
.streamlit/       Theme configuration
```

## Limitations
- Works with text-based PDFs. Scanned or handwritten notes need OCR (future work).
- Uses the free Gemini tier, so heavy use can hit rate limits.
- Quiz history lasts for the current session only.

## Future scope
- OCR for scanned notes and handwritten pages
- Support for slides, Word files and multiple documents
- Voice questions and spoken answers
- Saved study history and spaced-repetition reminders
- Shared study groups and a mobile-friendly version
- Running on IBM watsonx.ai / Granite models

## Author
**Umang** · [GitHub @umangjain17](https://github.com/umangjain17)
