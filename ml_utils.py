# ml_utils.py
from __future__ import annotations

from typing import List, Optional

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams, PointStruct
from settings import settings

QDRANT_COLLECTION_CANDIDATES = "candidate_embeddings"
QDRANT_COLLECTION_JOBS = "job_embeddings"

_model: Optional[SentenceTransformer] = None
_qdrant: Optional[QdrantClient] = None


def get_encoder() -> SentenceTransformer:
    global _model
    if _model is None:
        name = getattr(settings, "MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")
        _model = SentenceTransformer(name)
    return _model


def embedding_dim() -> int:
    return get_encoder().get_sentence_embedding_dimension()


def get_qdrant() -> QdrantClient:
    global _qdrant
    if _qdrant is None:
        _qdrant = QdrantClient(
            url=settings.QDRANT_URL,
            api_key=(settings.QDRANT_API_KEY or None),
            timeout=30,
        )
    return _qdrant


def ensure_collections() -> int:
    dim = embedding_dim()
    q = get_qdrant()
    for name in (QDRANT_COLLECTION_CANDIDATES, QDRANT_COLLECTION_JOBS):
        try:
            q.get_collection(name)
        except Exception:
            q.create_collection(
                collection_name=name,
                vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
            )
    return dim


def embed_text(text: str) -> List[float]:
    v = get_encoder().encode(text, normalize_embeddings=True)
    return v.tolist()


def upsert_embedding(collection: str, pid: int, vector: List[float], payload: dict) -> None:
    q = get_qdrant()
    q.upsert(
        collection_name=collection,
        points=[PointStruct(id=pid, vector=vector, payload=payload)],
    )


def search_embeddings(collection: str, vector: List[float], top_k: int = 5):
    q = get_qdrant()
    return q.search(
        collection_name=collection,
        query_vector=vector,
        limit=top_k,
        with_payload=True,
        with_vectors=False,
    )
