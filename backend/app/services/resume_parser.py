"""
Resume ingestion: turns an uploaded PDF/text file into raw text, then extracts a
skills/technologies list via a curated taxonomy match against the text.

This deliberately avoids a heavyweight NER model -- a resume's skill section is
short and keyword-dense, so taxonomy matching is fast, dependency-light, and
"good enough" to drive retrieval query construction, which is all this needs to do.
"""
import io
import re
from typing import List

from pypdf import PdfReader

# Curated taxonomy grouped loosely by domain. Extend freely -- it directly controls
# what the retrieval query (and therefore question topics) can pick up on.
SKILL_TAXONOMY = [
    # Languages
    "python", "java", "c++", "c#", "javascript", "typescript", "sql", "r", "go", "rust",
    # AI/ML
    "machine learning", "deep learning", "pytorch", "tensorflow", "scikit-learn",
    "keras", "nlp", "computer vision", "llm", "rag", "retrieval-augmented generation",
    "langchain", "langgraph", "huggingface", "transformers", "reinforcement learning",
    "generative ai", "prompt engineering", "fine-tuning", "embeddings", "vector database",
    "chromadb", "faiss", "pinecone", "xgboost", "random forest", "neural network",
    "cnn", "rnn", "lstm", "gan", "bert", "gpt",
    # Backend / systems
    "fastapi", "flask", "django", "node.js", "express", "rest api", "graphql",
    "microservices", "docker", "kubernetes", "aws", "azure", "gcp", "ci/cd",
    "postgresql", "mysql", "mongodb", "redis", "sqlite", "kafka", "rabbitmq",
    "system design", "api design", "celery", "websocket", "grpc",
    # Data / analytics
    "pandas", "numpy", "power bi", "tableau", "looker", "excel", "data analysis",
    "data visualization", "etl", "airflow", "spark", "hadoop", "redshift", "snowflake",
    "statistics", "a/b testing", "streamlit", "plotly", "fivetran", "lookml",
    # Frontend
    "react", "next.js", "vue", "angular", "html", "css", "tailwind",
    # General SE
    "git", "github", "testing", "unit testing", "agile", "linux", "bash",
]


def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    text_parts = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(text_parts).strip()


def extract_text(filename: str, file_bytes: bytes) -> str:
    """Dispatch on extension. Falls back to utf-8 decode for plain text resumes."""
    if filename.lower().endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    return file_bytes.decode("utf-8", errors="ignore").strip()


def extract_skills(resume_text: str) -> List[str]:
    text_lower = resume_text.lower()
    found = []
    for skill in SKILL_TAXONOMY:
        # word-boundary-ish match so "r" doesn't match inside "for", etc.
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, text_lower):
            found.append(skill)
    return found


def extract_candidate_name(resume_text: str) -> str:
    """Best-effort: assume the first non-empty line that looks like a name."""
    for line in resume_text.splitlines():
        line = line.strip()
        if 2 <= len(line.split()) <= 4 and len(line) < 60 and not any(c.isdigit() for c in line):
            return line
    return "Candidate"
