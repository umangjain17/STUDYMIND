# StudyMind 📚

AI study assistant that answers **only from your own notes**, with page citations.

## Features
- Upload a PDF of notes
- Ask questions: grounded answers with page numbers, or "Not found in your notes."
- Summary, flashcards and quizzes generated from your notes
- Weak-topic tracking and targeted practice quizzes
- Progress dashboard (accuracy by topic)
- Explanations in English, Hindi or Bengali

## How it works (RAG)
PDF -> text per page -> chunks (with page numbers) -> Gemini embeddings stored in ChromaDB -> retrieve the most relevant chunks for a question -> Gemini answers using only those chunks.

## Tech stack
Python, Streamlit, PyPDF, ChromaDB, Google Gemini API (generation + embeddings), pandas

## Run locally
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
Create a `.env` file containing `GEMINI_API_KEY=your_key`, then:
```
python -m streamlit run app.py
```

## Project files
- `core.py`: the RAG pipeline and prompts
- `app.py`: the Streamlit interface
- `list_models.py`: lists Gemini models available to your key
