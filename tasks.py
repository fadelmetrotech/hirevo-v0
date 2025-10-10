from __future__ import annotations
from typing import Dict, List, Optional

from celery_app import celery
from settings import settings
import qdrantclient as qc
from qdrant_client.http.models import PointStruct
from embeddings import embed_texts
from skills import normalize_terms


def _embed(text: str) -> List[float]:
    return embed_texts([text or ""], dim=settings.QDRANT_VECTOR_SIZE)[0].tolist()


@celery.task(name="tasks.ping")
def ping(payload: Optional[dict] = None) -> dict:
    return {"ok": True, "seen": payload or {}}


@celery.task(name="tasks.embed_job")
def embed_job(job_id: int, title: str, description: Optional[str], role_title: Optional[str] = None,
              skills_required: Optional[List[str]] = None, timezone: Optional[str] = None,
              budget_min: Optional[int] = None, budget_max: Optional[int] = None,
              company_name: Optional[str] = None, location: Optional[str] = None) -> Dict:
    qc.ensure_collections(settings.QDRANT_VECTOR_SIZE)
    text = description or title or ""
    vec = _embed(text)
    payload = {
        "type": "job",
        "job_id": job_id,
        "title": title,
        "role_title": role_title,
        "description": description,
        "skills": (skills_required or []),
        "timezone": timezone,
        "budget_min": budget_min,
        "budget_max": budget_max,
        "company_name": company_name,
        "location": location,
    }
    qc.upsert_job(job_id, vec, payload)
    return {"ok": True, "job_id": job_id}


@celery.task(name="tasks.embed_candidate")
def embed_candidate(
    candidate_id: int,
    name: str,
    email: Optional[str],
    skills: Optional[List[str]],
    resume_text: Optional[str],
    job_id: Optional[int] = None,
    timezone: Optional[str] = None,
    rate: Optional[int] = None,
    years_exp: Optional[int] = None,
    location: Optional[str] = None,
) -> Dict:
    qc.ensure_collections(settings.QDRANT_VECTOR_SIZE)
    basis = resume_text or (" ".join(skills or []) if skills else (name or ""))
    vec = _embed(basis)
    payload = {
        "type": "candidate",
        "candidate_id": candidate_id,
        "name": name,
        "email": email,
        "skills": normalize_terms(skills or []),
        "resume_text": resume_text,
        "timezone": timezone,
        "rate": rate,
        "years_exp": years_exp,
        "location": location,
    }
    qc.upsert_candidate(candidate_id, vec, payload)
    return {"ok": True, "candidate_id": candidate_id}


@celery.task(name="tasks.process_resume_upload")
def process_resume_upload(candidate_id: int, resume_text: str, name: Optional[str] = None, email: Optional[str] = None,
                          skills: Optional[List[str]] = None, job_id: Optional[int] = None,
                          timezone: Optional[str] = None, rate: Optional[int] = None,
                          years_exp: Optional[int] = None, location: Optional[str] = None) -> Dict:
    qc.ensure_collections(settings.QDRANT_VECTOR_SIZE)
    text = (resume_text or "").strip() or (" ".join(skills or [])) or (name or "")
    vec = _embed(text)
    payload = {
        "type": "candidate",
        "candidate_id": candidate_id,
        "name": name,
        "email": email,
        "skills": normalize_terms(skills or []),
        "resume_text": text,
        "timezone": timezone,
        "rate": rate,
        "years_exp": years_exp,
        "location": location,
    }
    qc.upsert_candidate(candidate_id, vec, payload)
    return {"ok": True, "candidate_id": candidate_id, "indexed_len": len(text)}


@celery.task(name="tasks.batch_recompute_embeddings")
def batch_recompute_embeddings() -> Dict:
    qc.ensure_collections(settings.QDRANT_VECTOR_SIZE)
    return {"ok": True, "msg": "batch recompute scheduled"}


@celery.task(name="tasks.daily_fairness_audit")
def daily_fairness_audit() -> Dict:
    return {"ok": True, "audited": True}


@celery.task(name="tasks.update_match_recommendations")
def update_match_recommendations(job_id: int) -> Dict:
    return {"ok": True, "job_id": job_id, "updated": True}
