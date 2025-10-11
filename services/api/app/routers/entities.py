# services/api/app/routers/entities.py
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, load_only
from pydantic import BaseModel

from ..db import get_session
from ..models import Job, JobSeeker

router = APIRouter()

# --------- Pydantic response models ---------

class JobOut(BaseModel):
    id: str
    title: str
    level: str
    must_have_skills: List[str]
    nice_to_have_skills: List[str]
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    status: Optional[str] = None

class CandidateOut(BaseModel):
    id: str
    full_name: str
    skills: List[str]
    desired_salary: Optional[int] = None
    timezone: Optional[str] = None

# --------- Routes ---------

@router.get("/jobs", response_model=List[JobOut])
def list_jobs(db: Session = Depends(get_session)):
    rows = (
        db.query(Job)
        .order_by(Job.created_at.desc())
        .limit(100)
        .all()
    )
    return [
        JobOut(
            id=str(j.id),
            title=j.title,
            level=j.level,
            must_have_skills=j.must_have_skills or [],
            nice_to_have_skills=j.nice_to_have_skills or [],
            salary_min=getattr(j, "salary_min", None),
            salary_max=getattr(j, "salary_max", None),
            status=getattr(j, "status", None),
        )
        for j in rows
    ]


@router.get("/candidates", response_model=List[CandidateOut])
def list_candidates(db: Session = Depends(get_session)):
    try:
        # Load only columns that exist in your current table schema.
        rows = (
            db.query(JobSeeker)
            .options(
                load_only(
                    JobSeeker.id,
                    JobSeeker.full_name,
                    JobSeeker.timezone,
                    JobSeeker.desired_salary,
                    JobSeeker.skills,
                )
            )
            .limit(100)
            .all()
        )
        return [
            CandidateOut(
                id=str(s.id),
                full_name=getattr(s, "full_name", "") or "",
                skills=(getattr(s, "skills", None) or []),
                desired_salary=getattr(s, "desired_salary", None),
                timezone=getattr(s, "timezone", None),
            )
            for s in rows
        ]
    except Exception as e:
        # Temporary: bubble exact error to help diagnose quickly
        raise HTTPException(status_code=500, detail=f"/candidates failed: {e}")
