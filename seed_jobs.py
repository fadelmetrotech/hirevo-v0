from __future__ import annotations

from sqlalchemy.orm import Session
from db import SessionLocal, Job
from skills import extract_skills, normalize_terms
import qdrantclient as qc
from settings import settings
from embeddings import embed_texts
import os
import json


def _load_jobs_from_file() -> list[dict]:
    path = os.path.join("data", "jobs.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f) or []
        except Exception:
            return []
    return []


jobs = [
    {
        "role_title": "Frontend Developer",
        "description": "Build a dashboard with charts using React and Next.js",
        "skills_required": ["React", "Next.js", "Tailwind"],
        "timezone": "UTC+1",
        "budget_min": 1200,
        "budget_max": 2500,
    },
    {
        "role_title": "Backend Developer",
        "description": "API developer needed with Python and FastAPI experience.",
        "skills_required": ["Python", "FastAPI", "PostgreSQL"],
        "timezone": "UTC+0",
        "budget_min": 1000,
        "budget_max": 2000,
    },
    {
        "role_title": "Fullstack Engineer",
        "description": "Looking for a React + Node.js dev to build scalable applications.",
        "skills_required": ["React", "Node.js", "GraphQL"],
        "timezone": "UTC+2",
        "budget_min": 1500,
        "budget_max": 2800,
    },
    {
        "role_title": "Data Visualization Engineer",
        "description": "Create interactive dashboards using D3.js and Charts.",
        "skills_required": ["React", "D3", "Charts"],
        "timezone": "UTC+1",
        "budget_min": 1300,
        "budget_max": 2200,
    },
    {
        "role_title": "Mobile Developer",
        "description": "Develop a cross-platform app with React Native.",
        "skills_required": ["React", "React Native", "TypeScript"],
        "timezone": "UTC+3",
        "budget_min": 1400,
        "budget_max": 2600,
    },
]


def seed():
    db: Session = SessionLocal()
    try:
        qc.ensure_collections(settings.QDRANT_VECTOR_SIZE)
        created = 0
        source = _load_jobs_from_file() or jobs
        for j in source:
            bmin = j.get("budget_min")
            bmax = j.get("budget_max")
            if bmin is None or bmax is None:
                rng = j.get("budget_range") or [None, None]
                bmin, bmax = rng[0], rng[1]
            obj = Job(
                title=j.get("title") or j.get("role_title") or "",
                role_title=j.get("role_title"),
                description=j.get("description"),
                skills_required=j.get("skills_required"),
                timezone=j.get("timezone"),
                budget_min=bmin,
                budget_max=bmax,
            )
            db.add(obj)
            db.flush()  # get autoincrement id

            text = (obj.description or obj.title or "").strip()
            vec = embed_texts([text], dim=settings.QDRANT_VECTOR_SIZE)[0].tolist()
            skills_payload = normalize_terms(
                obj.skills_required or extract_skills(f"{obj.title}. {obj.description or ''}")
            )
            try:
                qc.upsert_job(obj.id, vec, {
                    "type": "job",
                    "job_id": obj.id,
                    "title": obj.title,
                    "role_title": obj.role_title,
                    "description": obj.description,
                    "skills": skills_payload,
                    "timezone": obj.timezone,
                    "budget_min": obj.budget_min,
                    "budget_max": obj.budget_max,
                    "company_name": None,
                    "location": None,
                })
            except Exception:
                pass
            created += 1

        db.commit()
        print(f"Inserted {created} jobs into the DB.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
