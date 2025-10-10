from __future__ import annotations

from sqlalchemy.orm import Session
from db import SessionLocal, Candidate
from settings import settings
from embeddings import embed_texts
import qdrantclient as qc
from skills import normalize_terms
import os
import json

# Optional: load from data/candidates.json if present
def _load_candidates_from_file() -> list[dict]:
    path = os.path.join("data", "candidates.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f) or []
        except Exception:
            return []
    return []


candidates = [
    {
        "name": "Jane Doe",
        "about": "Frontend engineer with focus on dashboards and UI libraries.",
        "skills": ["React", "Next.js", "Tailwind"],
        "rate": 22,
        "timezone": "UTC+1",
        "years_exp": 3,
        "last_active_days": 5,
        "github_url": "https://github.com/jane",
    },
    {
        "name": "Ali Ahmed",
        "about": "Fullstack developer with Node.js and GraphQL experience.",
        "skills": ["React", "Node.js", "GraphQL", "TypeScript"],
        "rate": 28,
        "timezone": "UTC+0",
        "years_exp": 4,
        "last_active_days": 10,
        "github_url": "https://github.com/ali",
    },
    {
        "name": "Sara Lee",
        "about": "Frontend dev specializing in Next.js and animations.",
        "skills": ["React", "Next.js", "TypeScript", "Tailwind"],
        "rate": 25,
        "timezone": "UTC+2",
        "years_exp": 2,
        "last_active_days": 7,
        "github_url": "https://github.com/sara",
    },
    {
        "name": "Maria Gonzalez",
        "about": "Dashboard expert with D3.js for charts and data visualization.",
        "skills": ["React", "D3", "Charts", "Next.js"],
        "rate": 30,
        "timezone": "UTC+1",
        "years_exp": 5,
        "last_active_days": 2,
        "github_url": "https://github.com/maria",
    },
    {
        "name": "Omar Farouk",
        "about": "Backend engineer with FastAPI and PostgreSQL.",
        "skills": ["Python", "FastAPI", "PostgreSQL"],
        "rate": 20,
        "timezone": "UTC+3",
        "years_exp": 3,
        "last_active_days": 15,
        "github_url": "https://github.com/omar",
    },
]

def seed():
    db: Session = SessionLocal()
    try:
        qc.ensure_collections(settings.QDRANT_VECTOR_SIZE)
        created = 0
        items = _load_candidates_from_file() or candidates
        for cand in items:
            obj = Candidate(
                name=cand.get("name"),
                about=cand.get("about"),
                skills=cand.get("skills"),
                rate=cand.get("rate"),
                timezone=cand.get("timezone"),
                years_exp=cand.get("years_exp"),
                last_active_days=cand.get("last_active_days"),
                github_url=cand.get("github_url"),
            )
            db.add(obj)
            db.flush()

            basis = obj.about or (" ".join(obj.skills or []) if obj.skills else obj.name)
            vec = embed_texts([basis], dim=settings.QDRANT_VECTOR_SIZE)[0].tolist()
            try:
                qc.upsert_candidate(obj.id, vec, {
                    "type": "candidate",
                    "candidate_id": obj.id,
                    "name": obj.name,
                    "email": None,
                    "skills": normalize_terms(obj.skills or []),
                    "resume_text": None,
                    "timezone": obj.timezone,
                    "rate": obj.rate,
                    "years_exp": obj.years_exp,
                    "location": None,
                })
            except Exception:
                pass
            created += 1

        db.commit()
        print(f"Inserted {created} candidates into the DB.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
