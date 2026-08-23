import os
import threading

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import candidates, interview, results
try:
    from app.services.rag import ensure_knowledge_base_index
except Exception:
    # Optional RAG dependencies (chromadb, sentence-transformers) may be absent in
    # the lightweight demo build. Provide a no-op fallback so the app still starts.
    def ensure_knowledge_base_index():
        print("Knowledge base index skipped: optional dependencies missing.")
        return 0

cors_origins = os.getenv("CORS_ORIGINS", "*")
allowed_origins = [origin.strip() for origin in cors_origins.split(",") if origin.strip()]

app = FastAPI(
    title="AI-Powered Candidate Screening System",
    description="RAG-driven role-based technical interview simulator.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins if allowed_origins and allowed_origins != ["*"] else ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()
    threading.Thread(target=ensure_knowledge_base_index, daemon=True).start()


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(candidates.router)
app.include_router(interview.router)
app.include_router(results.router)
