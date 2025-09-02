import uuid
from sqlalchemy.orm import Session
from db import SessionLocal, Job

jobs = [
    {
        "role_title": "Frontend Developer",
        "description": "Build a dashboard with charts using React and Next.js",
        "skills_required": ["React", "Next.js", "Tailwind"],
        "timezone": "UTC+1",
        "budget_min": 1200,
        "budget_max": 2500
    },
    {
        "role_title": "Backend Developer",
        "description": "API developer needed with Python and FastAPI experience.",
        "skills_required": ["Python", "FastAPI", "PostgreSQL"],
        "timezone": "UTC+0",
        "budget_min": 1000,
        "budget_max": 2000
    },
    {
        "role_title": "Fullstack Engineer",
        "description": "Looking for a React + Node.js dev to build scalable applications.",
        "skills_required": ["React", "Node.js", "GraphQL"],
        "timezone": "UTC+2",
        "budget_min": 1500,
        "budget_max": 2800
    },
    {
        "role_title": "Data Visualization Engineer",
        "description": "Create interactive dashboards using D3.js and Charts.",
        "skills_required": ["React", "D3", "Charts"],
        "timezone": "UTC+1",
        "budget_min": 1300,
        "budget_max": 2200
    },
    {
        "role_title": "Mobile Developer",
        "description": "Develop a cross-platform app with React Native.",
        "skills_required": ["React", "React Native", "TypeScript"],
        "timezone": "UTC+3",
        "budget_min": 1400,
        "budget_max": 2600
    }
]

def seed():
    db: Session = SessionLocal()
    for j in jobs:
        obj = Job(
            id=str(uuid.uuid4()),
            role_title=j["role_title"],
            description=j["description"],
            skills_required=j["skills_required"],
            timezone=j["timezone"],
            budget_min=j["budget_min"],
            budget_max=j["budget_max"]
        )
        db.add(obj)
    db.commit()
    db.close()
    print(f"✅ Inserted {len(jobs)} jobs into the DB.")

if __name__ == "__main__":
    seed()
