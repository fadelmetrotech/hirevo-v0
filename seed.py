# seed.py
import uuid
from db import SessionLocal, Job, Candidate

def seed():
    db = SessionLocal()

    # --- Clear old demo data ---
    db.query(Job).delete()
    db.query(Candidate).delete()
    db.commit()

    # --- Demo Jobs ---
    jobs = [
        Job(
            id=str(uuid.uuid4()),
            role_title="Frontend Developer",
            description="Build a dashboard with charts using React and Next.js",
            skills_required=["React", "Next.js", "Tailwind"],
            timezone="UTC+1",
            budget_min=1200,
            budget_max=2500,
        ),
        Job(
            id=str(uuid.uuid4()),
            role_title="Backend Developer",
            description="API developer needed with Python and FastAPI experience.",
            skills_required=["Python", "FastAPI", "PostgreSQL"],
            timezone="UTC+0",
            budget_min=1000,
            budget_max=2000,
        ),
        Job(
            id=str(uuid.uuid4()),
            role_title="Fullstack Engineer",
            description="Looking for a React + Node.js dev to build scalable applications.",
            skills_required=["React", "Node.js", "GraphQL"],
            timezone="UTC+2",
            budget_min=1500,
            budget_max=2800,
        ),
        Job(
            id=str(uuid.uuid4()),
            role_title="Data Visualization Engineer",
            description="Create interactive dashboards using D3.js and Charts.",
            skills_required=["React", "D3", "Charts"],
            timezone="UTC+1",
            budget_min=1300,
            budget_max=2200,
        ),
    ]

    # --- Demo Candidates ---
    candidates = [
        Candidate(
            id=str(uuid.uuid4()),
            name="Jane",
            about="Frontend dev, strong in React + Next.js",
            skills=["React", "Next.js", "TypeScript"],
            rate=20,
            timezone="UTC+1",
            years_exp=2,
            last_active_days=12,
            github_url="https://github.com/jane"
        ),
        Candidate(
            id=str(uuid.uuid4()),
            name="Ali",
            about="Backend developer with FastAPI/Postgres",
            skills=["Python", "FastAPI", "PostgreSQL"],
            rate=25,
            timezone="UTC+0",
            years_exp=3,
            last_active_days=30,
            github_url="https://github.com/ali"
        ),
        Candidate(
            id=str(uuid.uuid4()),
            name="Sara",
            about="Fullstack engineer, React + D3 charts",
            skills=["React", "D3", "JavaScript"],
            rate=30,
            timezone="UTC+2",
            years_exp=4,
            last_active_days=5,
            github_url="https://github.com/sara"
        ),
    ]

    db.add_all(jobs + candidates)
    db.commit()
    db.close()
    print("??? Database seeded with fresh demo jobs and candidates!")

if __name__ == "__main__":
    seed()
