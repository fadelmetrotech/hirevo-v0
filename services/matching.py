from __future__ import annotations

from typing import List, Optional, Dict, Tuple
from functools import lru_cache
import numpy as np

from settings import settings
from schemas import MatchResult, MatchResponse
from db import Job, Candidate  # type hints
import qdrantclient as qc
from embeddings import embed_texts

# Optional agents (function-style in this repo)
from backend.agents import fairness as fairness_agent
from backend.agents import negotiator as negotiator_agent
from backend.agents import simulator as simulator_agent

try:
    from sentence_transformers import CrossEncoder
    _HAS_CE = True
except Exception:
    _HAS_CE = False

@lru_cache(maxsize=1)
def _get_cross() -> Optional["CrossEncoder"]:
    if not settings.ENABLE_RERANK or not _HAS_CE:
        return None
    try:
        return CrossEncoder(settings.RERANK_MODEL_NAME)
    except Exception:
        return None

class MatchingService:
    def __init__(self):
        self.jobs_collection = settings.QDRANT_COLLECTION_JOBS
        self.cands_collection = settings.QDRANT_COLLECTION_CANDIDATES

    def embed(self, text: str) -> List[float]:
        return embed_texts([text or ""], dim=settings.QDRANT_VECTOR_SIZE)[0].tolist()

    def ensure_indexes(self) -> None:
        qc.ensure_collections(settings.QDRANT_VECTOR_SIZE)

    def _rerank_pairs(self, pairs: List[Tuple[str, str]]) -> Optional[List[int]]:
        ce = _get_cross()
        if not ce or not pairs:
            return None
        try:
            rr = ce.predict(pairs)
            return list(np.argsort(rr)[::-1])
        except Exception:
            return None

    def _to_match_result(self, pt, job_id: Optional[int] = None) -> MatchResult:
        return MatchResult(
            candidate_id=int(pt.id) if job_id is not None else None,
            job_id=job_id if job_id is not None else int(pt.id),
            similarity_score=float(pt.score or 0.0),
            payload=pt.payload or {},
        )

    def find_candidates_for_job(
        self,
        job: Job,
        limit: int = 10,
        must_have: Optional[List[str]] = None,
        min_score: float = 0.0,
        rerank: bool = True,
    ) -> MatchResponse:
        self.ensure_indexes()
        jtext = f"{job.title}. {job.description or ''}"
        jvec = self.embed(jtext)
        flt = qc.make_filter(
            must_have_skills=must_have or [],
            metadata={
                "timezone": job.timezone,
                "budget_min": job.budget_min,
                "budget_max": job.budget_max,
            },
        )
        hits = qc.search_candidates(jvec, k=max(50, limit), flt=flt)

        ordered = list(hits)
        if rerank and settings.ENABLE_RERANK:
            pairs = []
            for h in hits:
                p = h.payload or {}
                ctext = p.get("resume_text") or " ".join(p.get("skills") or []) or p.get("name") or ""
                pairs.append((jtext, ctext))
            order = self._rerank_pairs(pairs)
            if order is not None:
                ordered = [hits[i] for i in order]

        results = [
            self._to_match_result(h, job_id=job.id)
            for h in ordered if (h.score or 0.0) >= min_score
        ][:limit]

        used = ["semantic"]
        if settings.ENABLE_RERANK and rerank:
            used.append("cross_encoder")
        return MatchResponse(matches=results, total_count=len(results), agents_used=used)

    def find_candidates_by_text(
        self,
        text: str,
        limit: int = 10,
        must_have: Optional[List[str]] = None,
        min_score: float = 0.0,
        rerank: bool = True,
    ) -> MatchResponse:
        self.ensure_indexes()
        vec = self.embed(text)
        flt = qc.make_filter(must_have_skills=must_have or [])
        hits = qc.search_candidates(vec, k=max(50, limit), flt=flt)

        ordered = list(hits)
        if rerank and settings.ENABLE_RERANK:
            pairs = []
            for h in hits:
                p = h.payload or {}
                ctext = p.get("resume_text") or " ".join(p.get("skills") or []) or p.get("name") or ""
                pairs.append((text, ctext))
            order = self._rerank_pairs(pairs)
            if order is not None:
                ordered = [hits[i] for i in order]

        results = [
            self._to_match_result(h, job_id=None)
            for h in ordered if (h.score or 0.0) >= min_score
        ][:limit]
        used = ["semantic"]
        if settings.ENABLE_RERANK and rerank:
            used.append("cross_encoder")
        return MatchResponse(matches=results, total_count=len(results), agents_used=used)

    def find_jobs_by_text(self, text: str, limit: int = 10) -> MatchResponse:
        self.ensure_indexes()
        vec = self.embed(text)
        hits = qc.search_jobs(vec, k=limit)
        results = [self._to_match_result(h, job_id=None) for h in hits]
        return MatchResponse(matches=results, total_count=len(results), agents_used=["semantic"])

    # --- Agent helpers ---
    def fairness_audit_for_job(self, job: Job, limit: int = 10) -> Dict:
        res = self.find_candidates_for_job(job, limit=limit)
        if not settings.ENABLE_FAIRNESS_AUDIT:
            return {"pass": True, "disparity": 0.0, "avgs": {}, "agents_used": []}
        matches = [
            {"score": m.similarity_score, "timezone": (m.payload or {}).get("timezone")}
            for m in res.matches
        ]
        audit = fairness_agent.audit_by_timezone(matches)
        audit["agents_used"] = ["fairness"]
        return audit

    def negotiate(self, job: Job, cand: Candidate) -> Dict:
        if not settings.ENABLE_NEGOTIATION:
            return {"proposed_rate": cand.rate or 0, "notes": ["negotiation disabled"]}
        j = {
            "budget_range": [job.budget_min or 0, job.budget_max or 0],
            "timezone": job.timezone or "UTC+0",
        }
        c = {"rate": cand.rate or 0, "timezone": cand.timezone or "UTC+0"}
        return negotiator_agent.negotiate(j, c)

    def simulate(self, job: Job, cand: Candidate) -> Dict:
        if not settings.ENABLE_SIMULATION:
            return {"eta_weeks": None, "milestones": [], "risks": ["simulation disabled"]}
        j = {
            "skills_required": job.skills_required or [],
            "budget_range": [job.budget_min or 0, job.budget_max or 0],
            "timezone": job.timezone or "UTC+0",
        }
        c = {
            "skills": (cand.skills or []),
            "years_exp": cand.years_exp or 0,
            "rate": cand.rate or 0,
            "timezone": cand.timezone or "UTC+0",
        }
        return simulator_agent.simulate_delivery(j, c)
