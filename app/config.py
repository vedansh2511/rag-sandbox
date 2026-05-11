"""Centralised env-driven config. Imported lazily by modules that need it."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv(
        "DATABASE_URL", "postgresql://rag:rag@localhost:5433/rag"
    )
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
    embedding_dim: int = 384
    rerank_model: str = os.getenv(
        "RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY")
    default_top_k: int = int(os.getenv("DEFAULT_TOP_K", "5"))
    hybrid_candidate_k: int = int(os.getenv("HYBRID_CANDIDATE_K", "20"))
    rrf_k: int = int(os.getenv("RRF_K", "60"))


settings = Settings()
