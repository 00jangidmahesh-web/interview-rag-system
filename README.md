# Interview RAG System

AI-powered role-based candidate screening platform that uploads a resume, infers relevant skills, retrieves knowledge using RAG, asks grounded technical interview questions, records spoken answers with OpenAI Whisper, and produces a structured summary.

## Features

- Resume upload for PDF or text files
- Skill extraction based on a curated taxonomy
- Role selection for AI/ML Engineer, Backend Engineer, and Data Analyst
- Role-specific knowledge base retrieval using ChromaDB + sentence-transformers
- Question generation grounded in retrieved context
- Interview flow with session persistence in SQLite
- Voice-enabled question playback using browser text-to-speech
- Voice answer transcription using OpenAI Whisper
- Final summary with topic coverage and answer heuristics

## Architecture

- Frontend: React + Vite
- Backend: FastAPI
- Database: SQLite + SQLAlchemy
- Vector store: ChromaDB
- Embeddings: sentence-transformers
- LLM: OpenAI GPT models for question generation and transcription

## Project structure

```text
.
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── routers/
│   │   └── services/
│   ├── data/
│   │   └── knowledge_base/
│   └── scripts/
│       └── ingest_knowledge_base.py
├── frontend/
│   ├── src/
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── requirements.txt
├── .gitignore
├── .env.example
├── README.md
└── LICENSE (optional if you add one)
```

## Prerequisites

- Python 3.11
- Node.js 18+
- Git
- An OpenAI API key for better LLM + Whisper functionality

## Setup

### 1. Backend

```powershell
cd backend
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip setuptools wheel
pip install -r ..\requirements.txt
Copy-Item ..\.env.example .env
python scripts\ingest_knowledge_base.py
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Then open:

```text
http://localhost:5173
```

### 3. Render deployment

This repo includes a `render.yaml` blueprint for Render deployment.

Backend service:
- root directory: `backend`
- build command: `pip install -r requirements.txt`
- start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

Frontend service:
- root directory: `frontend`
- build command: `npm install && npm run build`
- publish directory: `dist`
- set `VITE_API_BASE_URL` to the backend URL

## Environment variables

Create a `.env` file in the backend folder with values like:

```env
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini
WHISPER_MODEL=whisper-1
DATABASE_URL=sqlite:///./interview.db
CHROMA_PERSIST_DIR=./chroma_store
KNOWLEDGE_BASE_DIR=./data/knowledge_base
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

## How it works

1. Upload a resume or text document.
2. Extract relevant skills from the resume.
3. Select a role such as AI/ML Engineer or Backend Engineer.
4. Query a role-specific knowledge base through RAG.
5. Generate grounded interview questions.
6. Ask the candidate questions in sequence.
7. Use speech-to-text for spoken answers.
8. Show final topic coverage and summary analytics.

## Notes

- The project includes starter knowledge-base content so it runs without adding large copyrighted textbook PDFs.
- Replace the starter knowledge base files with your own role corpus for production-style interviews.
- The app is designed to run without a key as a fallback, but OpenAI improves question generation and voice transcription.

## License

This project is provided for educational and demo use.l next step.- No auth — out of scope for this assignment, but `models.py` is structured so adding a
  `User` table and session ownership would be a small change.
