from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/yt_factchecker"
    GEMINI_API_KEY: str = ""
    ENVIRONMENT: str = "development"

    # Processing limits
    MAX_CLAIMS_PER_VIDEO: int = 50
    CHUNK_SIZE_WORDS: int = 300
    CHUNK_OVERLAP_WORDS: int = 50
    EVIDENCE_SOURCES_PER_CLAIM: int = 5

    # JWT Authentication
    JWT_SECRET_KEY: str = "change-me-in-production-use-a-real-secret-key"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # File uploads
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 100

    # RAG & Vector DB
    FAISS_INDEX_DIR: str = "uploads/faiss_index"
    EMBEDDING_MODEL: str = "models/text-embedding-004"
    EMBEDDING_DIM: int = 768
    RAG_TOP_K: int = 5

    # Performance
    ENABLE_BACKGROUND_INDEXING: bool = True
    CACHE_TTL_SECONDS: int = 3600

    model_config = SettingsConfigDict(env_file=".env")


@lru_cache()
def get_settings() -> Settings:
    return Settings()

