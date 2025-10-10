from __future__ import annotations

from typing import List, Optional, Dict, Any, Iterable, Tuple

from qdrant_client import QdrantClient
from qdrant_client.http.models import (
    Distance,
    VectorParams,
    Filter,
    FieldCondition,
    MatchValue,
    Range,
)
from qdrant_client.models import PointStruct
from settings import settings

CANDS = settings.QDRANT_COLLECTION_CANDIDATES
JOBS = settings.QDRANT_COLLECTION_JOBS

_client: Optional[QdrantClient] = None


def client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(
            url=settings.QDRANT_URL,
            api_key=None,
            timeout=30,
            prefer_grpc=False,
        )
    return _client


def ensure_collections(vector_size: int) -> None:
    c = client()
    for name in (CANDS, JOBS):
        try:
            c.get_collection(name)
        except Exception:
            c.create_collection(
                collection_name=name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )


def reset_collections(vector_size: int) -> None:
    c = client()
    for name in (CANDS, JOBS):
        try:
            c.delete_collection(name)
        except Exception:
            pass
        c.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )


def upsert_points(collection: str, points: List[PointStruct]) -> None:
    if not points:
        return
    client().upsert(collection_name=collection, points=points, wait=True)


def upsert_candidate(cid: int | str, vector: List[float], payload: dict) -> None:
    upsert_points(CANDS, [PointStruct(id=cid, vector=vector, payload=payload)])


def upsert_job(jid: int | str, vector: List[float], payload: dict) -> None:
    upsert_points(JOBS, [PointStruct(id=jid, vector=vector, payload=payload)])


def upsert_candidates(items: Iterable[Tuple[int | str, List[float], dict]]) -> None:
    points = [PointStruct(id=i, vector=v, payload=p) for (i, v, p) in items]
    upsert_points(CANDS, points)


def upsert_jobs(items: Iterable[Tuple[int | str, List[float], dict]]) -> None:
    points = [PointStruct(id=i, vector=v, payload=p) for (i, v, p) in items]
    upsert_points(JOBS, points)


def _make_common_conds(
    must_have_skills: Optional[List[str]],
    metadata: Optional[Dict[str, Any]],
) -> list:
    conds: list = []
    if must_have_skills:
        for s in must_have_skills:
            conds.append(FieldCondition(key="skills", match=MatchValue(value=s)))
    if metadata:
        tz = metadata.get("timezone")
        if tz is not None:
            conds.append(FieldCondition(key="timezone", match=MatchValue(value=tz)))
    return conds


def make_candidate_filter(
    must_have_skills: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Optional[Filter]:
    conds = _make_common_conds(must_have_skills, metadata)
    if metadata:
        rmin = metadata.get("rate_min")
        rmax = metadata.get("rate_max")
        if rmin is not None:
            conds.append(FieldCondition(key="rate", range=Range(gte=rmin)))
        if rmax is not None:
            conds.append(FieldCondition(key="rate", range=Range(lte=rmax)))
    return Filter(must=conds) if conds else None


def make_job_filter(
    must_have_skills: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Optional[Filter]:
    conds = _make_common_conds(must_have_skills, metadata)
    if metadata:
        bmin = metadata.get("budget_min")
        bmax = metadata.get("budget_max")
        if bmin is not None:
            conds.append(FieldCondition(key="budget_min", range=Range(gte=bmin)))
        if bmax is not None:
            conds.append(FieldCondition(key="budget_max", range=Range(lte=bmax)))
    return Filter(must=conds) if conds else None


def search(collection: str, vector: List[float], k: int = 10, flt: Optional[Filter] = None):
    return client().search(
        collection_name=collection,
        query_vector=vector,
        limit=k,
        with_payload=True,
        with_vectors=False,
        query_filter=flt,
    )


def search_candidates(vector: List[float], k: int = 10, flt: Optional[Filter] = None):
    return search(CANDS, vector, k=k, flt=flt)


def search_jobs(vector: List[float], k: int = 10, flt: Optional[Filter] = None):
    return search(JOBS, vector, k=k, flt=flt)
