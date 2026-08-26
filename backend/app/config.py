"""
Central configuration for AgriClaim AI backend.
Reads settings from environment variables (see .env.example).
"""
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Settings:
    # LLM
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")

    # RAG
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "tfidf-local")
    VECTOR_DB_PATH: str = os.getenv("VECTOR_DB_PATH", os.path.join(BASE_DIR, "data", "vector_store.pkl"))
    DOCUMENTS_DIR: str = os.getenv("DOCUMENTS_DIR", os.path.join(BASE_DIR, "data", "documents"))

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", os.path.join(BASE_DIR, "data", "agriclaim.db"))

    # Server
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")

    # Demo mode: when true (or when no LLM key present), the system uses
    # deterministic, clearly-labelled fallback logic instead of calling a real LLM API.
    DEMO_MODE: bool = os.getenv("DEMO_MODE", "true").lower() == "true"

    # Uploads
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "10"))
    ALLOWED_IMAGE_EXT = {".jpg", ".jpeg", ".png"}
    ALLOWED_DOC_EXT = {".pdf", ".docx", ".txt", ".md"}
    UPLOAD_DIR: str = os.path.join(BASE_DIR, "data", "uploads")
    REPORTS_DIR: str = os.path.join(BASE_DIR, "data", "reports")


settings = Settings()

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.REPORTS_DIR, exist_ok=True)
os.makedirs(settings.DOCUMENTS_DIR, exist_ok=True)
os.makedirs(os.path.dirname(settings.DATABASE_URL), exist_ok=True)
