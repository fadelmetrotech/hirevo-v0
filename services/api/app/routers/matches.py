from fastapi import APIRouter, HTTPException
from typing import List
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
import os
from ..models import Job, JobSeeker
from ..schemas import MatchListOut, MatchOut, Reason

router = APIRouter()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/tm")
engine = create_engine(DATABASE_URL, echo=False, future=True)

def simple_score(job_skills, seeker_skills):
    job_must = set((job_skills or {}).get("must", []))
    job_nice = set((job_skills or {}).get("nice", []))
    seeker = set(seeker_skills or [])
    must_hits = job_must.intersection(seeker)
    nice_hits = job_nice.intersection(seeker)
    coverage = (len(must_hits) / max(1, len(job_must))) * 0.7 + (len(nice_hits) / max(1, len(job_nice) or [1])) * 0.3
    reasons = [
        Reason(label=f"Must-have overlap: {sorted(list(must_hits))}", weight=0.7),
        Reason(label=f"Nice-to-have overlap: {sorted(list(nice_hits))}", weight=0.3),
    ]
    return float(round(min(1.0, coverage), 4)), reasons

@router.get("/jobs/{job_id}", response_model=MatchListOut)
def get_matches_for_job(job_id: str, top_k: int = 10):
    with Session(engine) as session:
        job = session.get(Job, job_id)
        if not job:
            raise HTTPException(404, "Job not found")
        seekers = session.execute(select(JobSeeker)).scalars().all()
        items: List[MatchOut] = []
        for s in seekers:
            score, reasons = simple_score(
                {"must": job.must_have_skills or [], "nice": job.nice_to_have_skills or []},
                s.skills or []
            )
            items.append(MatchOut(
                id=f"{job.id}:{s.id}",
                score=score,
                reasons=reasons,
                counterpart_id=s.id,
                counterpart_name=s.full_name
            ))
        items.sort(key=lambda x: x.score, reverse=True)
        return MatchListOut(items=items[:top_k])

@router.get("/candidates/{seeker_id}", response_model=MatchListOut)
def get_matches_for_seeker(seeker_id: str, top_k: int = 10):
    with Session(engine) as session:
        seeker = session.get(JobSeeker, seeker_id)
        if not seeker:
            raise HTTPException(404, "Job seeker not found")
        jobs = session.execute(select(Job)).scalars().all()
        items: List[MatchOut] = []
        for j in jobs:
            score, reasons = simple_score(
                {"must": j.must_have_skills or [], "nice": j.nice_to_have_skills or []},
                seeker.skills or []
            )
            items.append(MatchOut(
                id=f"{j.id}:{seeker.id}",
                score=score,
                reasons=reasons,
                counterpart_id=j.id,
                counterpart_title=j.title
            ))
        items.sort(key=lambda x: x.score, reverse=True)
        return MatchListOut(items=items[:top_k])
