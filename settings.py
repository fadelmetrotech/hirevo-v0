"""
Centralized application settings.
Avoid heavy work at import; this file only defines config values.
"""
from typing import Optional, List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- Database ---
    DB_DIALECT: str = "sqlite"  # "sqlite" or "postgres"
    DATABASE_URL: Optional[str] = None  # optional override
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "tinymatcher"
    DB_USER: str = "user"
    DB_PASSWORD: str = "20122012"

    # SQLite path when DB_DIALECT=sqlite
    SQLITE_PATH: str = "tiny_matcher.db"

    # --- Qdrant ---
    QDRANT_HOST: str = "127.0.0.1"
    QDRANT_PORT: int = 6333
    QDRANT_URL: Optional[str] = None  # built from host/port if not provided
    QDRANT_API_KEY: str = ""
    QDRANT_COLLECTION_JOBS: str = "job_embeddings"
    QDRANT_COLLECTION_CANDIDATES: str = "candidate_embeddings"
    QDRANT_VECTOR_SIZE: int = 384

    # --- Embeddings & Rerank ---
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    MODEL_NAME: Optional[str] = None  # legacy alias; if set, prefer it
    ENABLE_RERANK: bool = False
    RERANK_MODEL_NAME: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # --- CORS ---
    ALLOW_ORIGINS: List[str] = ["*"]
    ALLOW_METHODS: List[str] = ["*"]
    ALLOW_HEADERS: List[str] = ["*"]

    # --- Matching defaults ---
    DEFAULT_MATCH_LIMIT: int = 10
    SIMILARITY_THRESHOLD: float = 0.0
    CROSS_ENCODER_THRESHOLD: float = 0.0
    HYBRID_WEIGHT: float = 0.25

    # --- Agents toggles ---
    ENABLE_FAIRNESS_AUDIT: bool = True
    ENABLE_NEGOTIATION: bool = True
    ENABLE_SIMULATION: bool = True

    # --- Redis (Celery) ---
    REDIS_URL: str = "redis://localhost:6379/0"

    # pydantic-settings v2 config
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Final SQLAlchemy URL used by the app
    @property
    def sqlalchemy_database_uri(self) -> str:
        """Legacy property used by existing code."""
        return self.database_uri

    @property
    def database_uri(self) -> str:
        """Build the SQLAlchemy DB URI from env or parts."""
        if self.DATABASE_URL:
            return self.DATABASE_URL
        if (self.DB_DIALECT or "").lower() == "sqlite":
            return f"sqlite:///{self.SQLITE_PATH}"
        # default to postgres if not sqlite
        return (
            "postgresql+psycopg://"
            f"{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    @property
    def qdrant_url(self) -> str:
        if self.QDRANT_URL:
            return self.QDRANT_URL
        return f"http://{self.QDRANT_HOST}:{self.QDRANT_PORT}"

    @property
    def effective_embedding_model(self) -> str:
        return self.MODEL_NAME or self.EMBEDDING_MODEL_NAME


settings = Settings()
