# scripts/seed.py
import os, sys, uuid
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

# Ensure REPO ROOT on sys.path (seed.py is in <repo>/scripts)
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from services.api.app.models import Base, User, JobSeeker, Startup, Job

# Use psycopg (v3) driver
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5433/tm")
engine = create_engine(DATABASE_URL, future=True)

def uid():
    return str(uuid.uuid4())

SEEKERS = [
    ("Alice Dev", ["python","fastapi","postgres","docker","qdrant"]),
    ("Bob ML", ["python","pandas","scikit-learn","mlflow","docker"]),
    ("Carol FE", ["react","nextjs","tailwind","typescript"]),
    ("Dan Ops", ["docker","k8s","aws","terraform"]),
    ("Eve Data", ["sql","dbt","postgres","airflow"]),
    ("Fay Front", ["react","zod","shadcn","playwright"]),
    ("Gus BE", ["fastapi","sqlalchemy","redis","celery"]),
    ("Hana Sec", ["sentry","auth","jwt","owasp"]),
    ("Ian Test", ["pytest","k6","playwright"]),
    ("Jade NLP", ["transformers","sbert","e5","qdrant"])
]

JOBS = [
    ("Backend Engineer", "mid", ["python","fastapi","postgres"], ["redis","celery"]),
    ("ML Engineer", "mid", ["python","scikit-learn","pandas"], ["mlflow","qdrant"]),
    ("Frontend Engineer", "mid", ["react","nextjs","tailwind"], ["typescript","playwright"]),
    ("DevOps", "senior", ["docker","aws"], ["terraform","k8s"]),
    ("Data Engineer", "mid", ["sql","postgres"], ["dbt","airflow"])
]

def get_or_create_founder(session: Session):
    existing = session.execute(select(User).where(User.email == "founder@startup.io")).scalar_one_or_none()
    if existing:
        startup = session.get(Startup, existing.id)
        if not startup:
            startup = Startup(
                id=existing.id, company_name="Acme Startup", timezone="UTC+1",
                budget=80000, required_skills=["python","react"]
            )
            session.add(startup)
        return existing, startup
    su = User(id=uid(), email="founder@startup.io", role="startup")
    st = Startup(
        id=su.id, company_name="Acme Startup", timezone="UTC+1",
        budget=80000, required_skills=["python","react"]
    )
    session.add_all([su, st])
    return su, st

def ensure_seekers(session: Session):
    existing_emails = {u.email for u in session.execute(select(User)).scalars()}
    created = 0
    for i,(name,skills) in enumerate(SEEKERS):
        email = f"{name.split()[0].lower()}@ex.com"
        if email in existing_emails:
            continue
        u = User(id=uid(), email=email, role="job_seeker")
        js = JobSeeker(id=u.id, full_name=name, timezone="UTC+1", desired_salary=40000+i*2000, skills=skills)
        session.add_all([u, js])
        created += 1
    return created

def ensure_jobs(session: Session, startup_id: str):
    exists = session.execute(select(Job).where(Job.startup_id == startup_id)).first()
    if exists:
        return 0, []
    job_ids = []
    for title, level, must, nice in JOBS:
        j = Job(
            id=uid(), startup_id=startup_id, title=title, level=level,
            must_have_skills=must, nice_to_have_skills=nice,
            timezone_overlap="UTC+0..UTC+3", salary_min=40000, salary_max=90000, status="open"
        )
        session.add(j); job_ids.append(j.id)
    return len(job_ids), job_ids

def main():
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        founder, startup = get_or_create_founder(s)
        created_seekers = ensure_seekers(s)
        created_jobs, job_ids = ensure_jobs(s, founder.id)
        s.commit()

        if not job_ids:
            job_ids = [s.execute(select(Job.id)).scalars().first()]

        one_job = job_ids[0]
        one_seeker = s.execute(select(JobSeeker.id)).scalars().first()

        print(f"OK: Seed complete (seekers +{created_seekers}, jobs +{created_jobs})")
        print(f"JOB_ID={one_job}")
        print(f"SEEKER_ID={one_seeker}")

if __name__ == "__main__":
    main()
