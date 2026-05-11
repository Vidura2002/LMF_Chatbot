"""
Centralized configuration using Pydantic Settings.
All values come from environment variables with safe defaults.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Groq LLM
    GROQ_API_KEY: str
    LLM_MODEL: str = "llama-3.3-70b-versatile"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"  # local HuggingFace model, no API key needed

    # Database
    DATABASE_URL: str

    # ChromaDB
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    CHROMA_COLLECTION_POLICIES: str = "inventory_policies"
    CHROMA_COLLECTION_SOPS: str = "warehouse_sops"
    CHROMA_COLLECTION_QUALITY: str = "quality_standards"
    CHROMA_COLLECTION_LOGISTICS: str = "logistics_docs"

    # Service
    AI_SERVICE_PORT: int = 8000
    LOG_LEVEL: str = "INFO"
    MAX_CONVERSATION_TURNS: int = 20
    MAX_RETRIEVAL_RESULTS: int = 10

    # Security
    API_SECRET_KEY: str = "dev-secret-change-in-production"
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:3001"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
