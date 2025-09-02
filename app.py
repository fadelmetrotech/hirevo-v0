import uuid, re
from typing import List, Dict, Tuple, Literal
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
import numpy as np

from db import SessionLocal, Job, Candidate, Feedback
from sentence_transformers import SentenceTransformer, CrossEncoder

# ✅ import auth router
from auth import router as auth_router

# ----------------- FastAPI -----------------
app = FastAPI(title="Tiny Matcher", version="2.0.0")
app.include_router(auth_router)  # add /auth endpoints

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def root():
    return {"ok": True, "msg": "Tiny Matcher running with PostgreSQL + Auth"}

# ----------------- Pydantic models -----------------
class JobIn(BaseModel):
    role_title: str
    description: str
    skills_required: List[str]
    timezone: str = "UTC+1"
    budget_range: Tuple[int, int] = (1200, 2500)


class CandIn(BaseModel):
    name: str
    about: str
    skills: List[str]
    rate: int
    timezone: str = "UTC+1"
    years_exp: int = 1
    last_active_days: int = 30
    github_url: str | None = None


class JobTextIn(BaseModel):
    text: str
    timezone: str = "UTC+1"


class SimIn(BaseModel):
    job_id: str
    profile_id: str


class NegIn(BaseModel):
    job_id: str
    profile_id: str


class FeedbackIn(BaseModel):
    job_id: str
    profile_id: str
    label: Literal["relevant", "not_relevant", "interview", "offer"]
    comment: str | None = None


# ----------------- Models -----------------
_EMB, _RR = None, None


def _emb_model():
    global _EMB
    if _EMB is None:
        _EMB = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _EMB


def _rerank_model():
    global _RR
    if _RR is None:
        _RR = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
    return _RR


def _embed(text: str):
    return _emb_model().encode([text], normalize_embeddings=True)[0]


# ----------------- Job parser -----------------
_SKILL_DICT = [
    "React", "Next.js", "TypeScript", "JavaScript", "Tailwind",
    "GraphQL", "Apollo", "Node.js", "Express", "Python", "Django",
    "FastAPI", "PostgreSQL", "MongoDB", "D3", "Charts"
]

def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\+\.\# ]", " ", text.lower())

def _extract_skills(text: str) -> List[str]:
    t = " " + _normalize(text) + " "
    out: List[str] = []
    for s in _SKILL_DICT:
        if (" " + s.lower() + " ") in t:
            out.append(s)
    if "graphql" in t and "Apollo" not in out:
        out.append("Apollo")
    return sorted(set(out))[:8]

def _infer_seniority(text: str) -> str:
    t = _normalize(text)
    if re.search(r"\b(senior|5\+|lead)\b", t): return "senior"
    if re.search(r"\b(mid|2\+|3\+)\b", t): return "mid"
    return "junior"

def parse_job_text(raw: str, default_tz="UTC+1") -> Dict:
    skills = _extract_skills(raw)
    if "Charts" in skills and "D3" not in skills:
        skills.append("D3")
    seniority = _infer_seniority(raw)
    budget = None
    m = re.search(r"\$(\d+)[^\d]+(\d+)", raw.replace(",", ""))
    if m:
        budget = [int(m.group(1)), int(m.group(2))]
    return {
        "role_title": "Parsed Role",
        "description": raw[:800],
        "skills_required": skills or ["React","TypeScript"],
        "must_have": [],
        "nice_to_have": [],
        "timezone": default_tz,
        "budget_range": budget or [1000, 2500],
        "inferred_seniority": seniority,
    }

# ----------------- Matching -----------------
def job_text(j: Dict) -> str:
    return f"{j['role_title']} {j['description']} skills: {', '.join(j['skills_required'])}"

def cand_text(c: Dict) -> str:
    return f"{c['about']} skills: {', '.join(c['skills'])}"

def recency_score(days: int) -> float:
    return max(0.0, min(1.0, 1 - days / 180))

def rate_fit(budget: Tuple[int,int], rate: int) -> float:
    low, high = budget
    if rate <= high: return 1.0
    return max(0.0, 1 - (rate - high)/max(1.0, high))

def tz_overlap(tj:str, tc:str) -> float:
    def to_int(t: str): return int(t.replace("UTC",""))
    diff = abs(to_int(tj) - to_int(tc))
    return max(0.0, min(1.0, (8 - diff)/8))

W = dict(skill=0.45, recency=0.15, seniority=0.15, rate=0.15, tz=0.10)

def score_job_candidates(job: Dict, candidates: List[Candidate], top_k: int = 5) -> List[Dict]:
    if not candidates: return []
    jv = _embed(job_text(job))
    cvecs = [_embed(cand_text(c.__dict__)) for c in candidates]
    sims = [float(np.dot(jv, cv)) for cv in cvecs]
    order_idx = np.argsort(sims)[::-1]
    results = []
    for i in order_idx:
        c = candidates[i].__dict__
        results.append({
            "profile_id": c["id"],
            "name": c["name"],
            "score": round(sims[i]*100,1),
            "skills": c["skills"]
        })
        if len(results) >= top_k: break
    return results

# ----------------- Endpoints -----------------
@app.post("/jobs")
def create_job(j: JobIn, db: Session = Depends(get_db)):
    obj = Job(
        id=str(uuid.uuid4()),
        role_title=j.role_title,
        description=j.description,
        skills_required=j.skills_required,
        timezone=j.timezone,
        budget_min=j.budget_range[0],
        budget_max=j.budget_range[1],
    )
    db.add(obj); db.commit()
    return {"id": obj.id}

@app.get("/jobs/all")
def get_all_jobs(db: Session = Depends(get_db)):
    jobs = db.query(Job).all()
    return [
        {
            "id": j.id,
            "role_title": j.role_title,
            "description": j.description,
            "skills_required": j.skills_required,
            "timezone": j.timezone,
            "budget_range": [j.budget_min, j.budget_max]
        } for j in jobs
    ]

@app.post("/candidates")
def create_candidate(c: CandIn, db: Session = Depends(get_db)):
    obj = Candidate(
        id=str(uuid.uuid4()),
        name=c.name,
        about=c.about,
        skills=c.skills,
        rate=c.rate,
        timezone=c.timezone,
        years_exp=c.years_exp,
        last_active_days=c.last_active_days,
        github_url=c.github_url,
    )
    db.add(obj); db.commit()
    return {"id": obj.id}

@app.get("/matches/{job_id}")
def matches(job_id: str, db: Session = Depends(get_db), top_k: int = 5):
    job = db.query(Job).filter(Job.id == job_id).first()
    cands = db.query(Candidate).all()
    if not job: return {"error": "job not found"}
    job_dict = {
        "id": job.id,
        "role_title": job.role_title,
        "description": job.description,
        "skills_required": job.skills_required,
        "timezone": job.timezone,
        "budget_min": job.budget_min,
        "budget_max": job.budget_max,
    }
    return score_job_candidates(job_dict, cands, top_k=top_k)

@app.post("/feedback")
def feedback(f: FeedbackIn, db: Session = Depends(get_db)):
    obj = Feedback(
        id=str(uuid.uuid4()),
        job_id=f.job_id,
        profile_id=f.profile_id,
        label=f.label,
        comment=f.comment,
    )
    db.add(obj); db.commit()
    return {"ok": True}
