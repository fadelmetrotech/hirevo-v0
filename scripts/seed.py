import uuid
from datetime import datetime
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from services.api.app.models import Base, User, JobSeeker, Startup, Job, Resume, ProfileGithub

import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5433/tm")
engine = create_engine(DATABASE_URL, future=True)

SEEKERS = [
    ("Alice Dev", ["python","fastapi","postgres"]),
    ("Bob ML", ["python","pandas","sklearn"]),
    ("Carol FE", ["react","nextjs","tailwind"]),
    ("Dan Data", ["postgres","dbt","etl"]),
    ("Eve Data", ["python","postgres"]),
    ("Fay DS", ["python","pytorch","numpy"]),
    ("Gus BE", ["fastapi","celery","redis"]),
    ("Hana Full", ["react","python","nextjs"]),
    ("Ian Ops", ["docker","k8s","terraform"]),
    ("Jade QA", ["pytest","playwright"]),
]

JOBS = [
    ("Backend Engineer", "senior", ["python","fastapi","postgres"], ["celery","redis"]),
    ("Data Engineer", "mid", ["postgres","etl"], ["dbt","airflow"]),
    ("ML Engineer", "mid", ["python","sklearn"], ["qdrant"]),
    ("Frontend Engineer", "mid", ["react","nextjs"], ["tailwind"]),
    ("DevOps", "mid", ["docker"], ["k8s"]),
]

def uid(): return uuid.uuid4()

def upsert_user(s: Session, email: str, role: str) -> User:
    existing = s.execute(select(User).where(User.email == email)).scalars().first()
    if existing:
        return existing
    u = User(id=uid(), email=email, role=role)
    s.add(u)
    return u

def main():
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        # Startup owner
        su = upsert_user(s, "founder@startup.io", "startup")
        st = s.get(Startup, su.id)
        if not st:
            st = Startup(
                id=su.id, company_name="Acme Startup", timezone="UTC+1",
                budget=80000, required_skills=["python","react"]
            )
            s.add(st)

        # Job seekers
        for i, (name, skills) in enumerate(SEEKERS):
            email = f"{name.split()[0].lower()}@ex.com"
            u = upsert_user(s, email, "job_seeker")
            js = s.get(JobSeeker, u.id)
            if not js:
                js = JobSeeker(
                    id=u.id, full_name=name, timezone="UTC+1",
                    desired_salary=40000 + i*2000, skills=skills
                )
                s.add(js)
                # one resume + profile each (light dummy rows)
                s.add(Resume(
                    id=uid(), job_seeker_id=js.id, object_key=f"resumes/{js.id}.txt",
                    text=f"Resume for {name}. Skills: {', '.join(skills)}"
                ))
                s.add(ProfileGithub(
                    id=uid(), job_seeker_id=js.id, username=name.split()[0].lower(),
                    profile_url=f"https://github.com/{name.split()[0].lower()}",
                    repo_count=3 + i, followers=10 + i, data={"langs": skills[:2]},
                    last_fetched=datetime.utcnow()
                ))

        # Jobs
        existing_jobs = s.execute(select(Job).where(Job.startup_id == st.id)).scalars().all()
        if not existing_jobs:
            for title, level, must, nice in JOBS:
                j = Job(
                    id=uid(), startup_id=st.id, title=title, level=level,
                    must_have_skills=must, nice_to_have_skills=nice,
                    timezone_overlap="UTC+0..UTC+3", salary_min=40000, salary_max=90000, status="open"
                )
                s.add(j)

        s.commit()

        one_job = s.execute(select(Job).order_by(Job.created_at)).scalars().first().id
        one_seeker = s.execute(select(JobSeeker).order_by(JobSeeker.created_at)).scalars().first().id
        print("OK: Seed complete (seekers +0, jobs +0) if no new rows were needed.")
        print(f"JOB_ID={one_job}")
        print(f"SEEKER_ID={one_seeker}")

if __name__ == "__main__":
    main()
