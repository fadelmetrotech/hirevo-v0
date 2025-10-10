from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from settings import settings
from db import Base, engine, SessionLocal, Job, Candidate
from schemas import JobCreate, JobOut, CandidateCreate, CandidateOut
from services.matching import MatchingService
from resume_utils import extract_text_from_file
from skills import extract_skills, normalize_terms
import qdrantclient as qc
from embeddings import get_embedder

app = FastAPI(title="Tiny Matcher API", version="2.2.0")

# Permissive CORS for local/dev (tighten later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


service = MatchingService()
embedder = get_embedder()


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    qc.ensure_collections(settings.VECTOR_DIM)


@app.get("/", tags=["health"])
def root():
    return {"status": "ok", "app": "tiny_matcher"}


@app.get("/health", tags=["health"])
def health():
    try:
        qc.ensure_collections(settings.VECTOR_DIM)
        _ = qc.client().get_collections()
        return {"status": "ok", "qdrant": True}
    except Exception:
        return {"status": "degraded", "qdrant": False}


# --------- Jobs ----------
@app.post("/jobs", response_model=JobOut, tags=["jobs"])
def create_job(payload: JobCreate, db: Session = Depends(get_db)):
    job = Job(
        title=payload.title,
        description=payload.description,
        role_title=payload.role_title,
        skills_required=payload.skills_required,
        timezone=payload.timezone,
        budget_min=payload.budget_min,
        budget_max=payload.budget_max,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Index in Qdrant (best-effort)
    try:
        qc.ensure_collections(settings.VECTOR_DIM)
        text = (job.description or job.title or "").strip()
        vec = embedder.embed_texts([text])[0]
        skills_payload = normalize_terms(
            (job.skills_required or []) or extract_skills(f"{job.title}. {job.description or ''}")
        )
        qc.upsert_job(
            job.id,
            vec,
            {
                "type": "job",
                "job_id": job.id,
                "title": job.title,
                "role_title": job.role_title,
                "description": job.description,
                "skills": skills_payload,
                "timezone": job.timezone,
                "budget_min": job.budget_min,
                "budget_max": job.budget_max,
                "company_name": None,
                "location": None,
            },
        )
    except Exception:
        pass

    return JobOut(
        id=job.id,
        title=job.title,
        description=job.description,
        role_title=job.role_title,
        skills_required=job.skills_required,
        timezone=job.timezone,
        budget_min=job.budget_min,
        budget_max=job.budget_max,
    )


@app.get("/jobs", response_model=List[JobOut], tags=["jobs"])
def list_jobs(db: Session = Depends(get_db)):
    items = db.query(Job).order_by(Job.id.desc()).all()
    return [
        JobOut(
            id=x.id,
            title=x.title,
            description=x.description,
            role_title=x.role_title,
            skills_required=x.skills_required,
            timezone=x.timezone,
            budget_min=x.budget_min,
            budget_max=x.budget_max,
        )
        for x in items
    ]


@app.get("/jobs/{job_id}", response_model=JobOut, tags=["jobs"])
def get_job(job_id: int, db: Session = Depends(get_db)):
    obj = db.get(Job, job_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobOut(
        id=obj.id,
        title=obj.title,
        description=obj.description,
        role_title=obj.role_title,
        skills_required=obj.skills_required,
        timezone=obj.timezone,
        budget_min=obj.budget_min,
        budget_max=obj.budget_max,
    )


# --------- Candidates ----------
@app.post("/candidates", response_model=CandidateOut, tags=["candidates"])
def create_candidate(payload: CandidateCreate, db: Session = Depends(get_db)):
    cand = Candidate(
        name=payload.name,
        email=payload.email,
        job_id=payload.job_id,
        skills=payload.skills,
        resume_text=payload.resume_text,
        about=payload.about,
        rate=payload.rate,
        years_exp=payload.years_exp,
        last_active_days=payload.last_active_days,
        timezone=payload.timezone,
        github_url=payload.github_url,
    )
    db.add(cand)
    db.commit()
    db.refresh(cand)

    # Index in Qdrant (best-effort)
    try:
        qc.ensure_collections(settings.VECTOR_DIM)
        basis = cand.resume_text or (" ".join(cand.skills or []) if cand.skills else cand.name) or ""
        vec = embedder.embed_texts([basis])[0]
        qc.upsert_candidate(
            cand.id,
            vec,
            {
                "type": "candidate",
                "candidate_id": cand.id,
                "name": cand.name,
                "email": cand.email,
                "skills": normalize_terms(cand.skills or []),
                "resume_text": cand.resume_text,
                "timezone": cand.timezone,
                "rate": cand.rate,
                "years_exp": cand.years_exp,
                "location": None,
            },
        )
    except Exception:
        pass

    return CandidateOut(
        id=cand.id,
        name=cand.name,
        email=cand.email,
        job_id=cand.job_id,
        skills=cand.skills,
        resume_text=cand.resume_text,
        about=cand.about,
        rate=cand.rate,
        years_exp=cand.years_exp,
        last_active_days=cand.last_active_days,
        timezone=cand.timezone,
        github_url=cand.github_url,
    )


@app.get("/candidates", response_model=List[CandidateOut], tags=["candidates"])
def list_candidates(db: Session = Depends(get_db)):
    items = db.query(Candidate).order_by(Candidate.id.desc()).all()
    out: List[CandidateOut] = []
    for c in items:
        out.append(
            CandidateOut(
                id=c.id,
                name=c.name,
                email=c.email,
                job_id=c.job_id,
                skills=c.skills,
                resume_text=c.resume_text,
                about=c.about,
                rate=c.rate,
                years_exp=c.years_exp,
                last_active_days=c.last_active_days,
                timezone=c.timezone,
                github_url=c.github_url,
            )
        )
    return out


@app.get("/candidates/{candidate_id}", response_model=CandidateOut, tags=["candidates"])
def get_candidate(candidate_id: int, db: Session = Depends(get_db)):
    c = db.get(Candidate, candidate_id)
    if not c:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return CandidateOut(
        id=c.id,
        name=c.name,
        email=c.email,
        job_id=c.job_id,
        skills=c.skills,
        resume_text=c.resume_text,
        about=c.about,
        rate=c.rate,
        years_exp=c.years_exp,
        last_active_days=c.last_active_days,
        timezone=c.timezone,
        github_url=c.github_url,
    )


# --------- Upload Resume (secure filename) ----------
@app.post("/candidates/upload_resume", response_model=CandidateOut, tags=["candidates"])
async def upload_resume(
    job_id: Optional[int] = Form(None),
    name: str = Form(...),
    email: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    os.makedirs("uploads", exist_ok=True)
    orig = Path(file.filename or "resume.bin").name  # drop any path parts
    ext = "".join(Path(orig).suffixes)[:10]          # keep short/safe extension
    safe_name = f"{uuid.uuid4().hex}{ext if ext else ''}"
    dest_path = os.path.join("uploads", safe_name)
    with open(dest_path, "wb") as f:
        f.write(await file.read())

    text, _kind = extract_text_from_file(dest_path)
    skills_extracted = extract_skills(text)
    cand = Candidate(name=name, email=email, job_id=job_id, resume_text=text, skills=skills_extracted)
    db.add(cand)
    db.commit()
    db.refresh(cand)

    # Index in Qdrant (best-effort)
    try:
        qc.ensure_collections(settings.VECTOR_DIM)
        basis = text or name
        vec = embedder.embed_texts([basis])[0]
        qc.upsert_candidate(
            cand.id,
            vec,
            {
                "type": "candidate",
                "candidate_id": cand.id,
                "name": cand.name,
                "email": cand.email,
                "skills": normalize_terms(cand.skills or []),
                "resume_text": cand.resume_text,
                "timezone": cand.timezone,
                "rate": cand.rate,
                "years_exp": cand.years_exp,
                "location": None,
            },
        )
    except Exception:
        pass

    return CandidateOut(
        id=cand.id,
        name=cand.name,
        email=cand.email,
        job_id=cand.job_id,
        skills=cand.skills,
        resume_text=cand.resume_text,
        about=cand.about,
        rate=cand.rate,
        years_exp=cand.years_exp,
        last_active_days=cand.last_active_days,
        timezone=cand.timezone,
        github_url=cand.github_url,
    )


# --------- Match Endpoints ----------
def _resolve_limit(limit: Optional[int], top_k: Optional[int]) -> int:
    return int(limit if (limit is not None) else (top_k if (top_k is not None) else settings.DEFAULT_MATCH_LIMIT))


def _clip_score(s: float) -> float:
    try:
        return max(0.0, min(1.0, float(s)))
    except Exception:
        return 0.0


@app.get("/match/jobs/{job_id}/candidates", tags=["match"])
def match_candidates_for_job(
    job_id: int,
    limit: Optional[int] = Query(None, ge=1, le=50),
    top_k: Optional[int] = Query(None, ge=1, le=50),
    must_have: Optional[str] = Query(None, description="comma-separated skills"),
    min_score: float = Query(0.0, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    n = _resolve_limit(limit, top_k)
    mh = normalize_terms([s.strip() for s in must_have.split(",")]) if must_have else []
    text = f"{job.title or ''}. {job.description or ''}"
    vec = embedder.embed_texts([text])[0]
    hits = qc.search_candidates(vec, k=max(50, n), flt=qc.make_candidate_filter(must_have_skills=mh))
    items = []
    for h in hits:
        score = _clip_score(h.score or 0.0)
        if score < min_score:
            continue
        items.append(
            {"candidate_id": int(h.id), "similarity_score": score, "payload": (h.payload or {})}
        )
        if len(items) >= n:
            break
    return {"matches": items, "total_count": len(items), "agents_used": ["semantic"]}


# GET text → candidates; accept frontend's ?q=
@app.get("/match/text/candidates", tags=["match"])
def match_candidates_by_text(
    text: str = Query(..., min_length=1, alias="q"),
    top_k: int = Query(10, ge=1, le=50),
    min_score: float = Query(0.0, ge=0.0, le=1.0),
    must_have: Optional[str] = Query(None),
):
    mh = normalize_terms([s.strip() for s in must_have.split(",")]) if must_have else []
    vec = embedder.embed_texts([text])[0]
    hits = qc.search_candidates(vec, k=max(50, top_k), flt=qc.make_candidate_filter(must_have_skills=mh))
    items = []
    for h in hits:
        score = _clip_score(h.score or 0.0)
        if score < min_score:
            continue
        items.append({"id": int(h.id), "score": score, "payload": (h.payload or {})})
        if len(items) >= top_k:
            break
    return {"matches": items, "total_count": len(items), "agents_used": ["semantic"]}


# POST text → candidates
@app.post("/match/text/candidates", tags=["match"])
def match_candidates_by_text_post(body: dict):
    text = str(body.get("text") or "").strip()
    if not text:
        raise HTTPException(status_code=422, detail="text is required")
    top_k = int(body.get("top_k") or 10)
    min_score = float(body.get("min_score") or 0.0)
    must = str(body.get("must_have") or "")
    mh = normalize_terms([s.strip() for s in must.split(",") if s.strip()]) if must else []
    vec = embedder.embed_texts([text])[0]
    hits = qc.search_candidates(vec, k=max(50, top_k), flt=qc.make_candidate_filter(must_have_skills=mh))
    items = []
    for h in hits:
        score = _clip_score(h.score or 0.0)
        if score < min_score:
            continue
        items.append({"id": int(h.id), "score": score, "payload": (h.payload or {})})
        if len(items) >= top_k:
            break
    return {"matches": items, "total_count": len(items), "agents_used": ["semantic"]}


# GET text → jobs; accept frontend's ?q=
@app.get("/match/text/jobs", tags=["match"])
def match_jobs_by_text(
    query: str = Query(..., min_length=1, alias="q"),
    top_k: int = Query(10, ge=1, le=50),
):
    vec = embedder.embed_texts([query])[0]
    hits = qc.search_jobs(vec, k=top_k, flt=qc.make_job_filter())
    items = [{"id": int(h.id), "score": _clip_score(h.score or 0.0), "payload": (h.payload or {})} for h in hits]
    return {"matches": items, "total_count": len(items), "agents_used": ["semantic"]}
