"""
Centralized, env-driven configuration. Nothing else in the codebase should read
os.environ directly -- import `settings` from here instead, so all config is
discoverable in one place.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    whisper_model: str = "whisper-1"

    database_url: str = "sqlite:///./interview.db"

    chroma_persist_dir: str = "./chroma_store"
    knowledge_base_dir: str = "./data/knowledge_base"
    embedding_model: str = "all-MiniLM-L6-v2"

    chunk_size: int = 800
    chunk_overlap: int = 120
    retrieval_top_k: int = 4

    questions_per_session: int = 5


settings = Settings()

# Roles supported end-to-end (frontend, retrieval metadata filter, knowledge base folders)
SUPPORTED_ROLES = [
    "AI/ML Engineer",
    "Backend Engineer",
    "Data Analyst",
]