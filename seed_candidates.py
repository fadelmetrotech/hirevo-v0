import uuid
from sqlalchemy.orm import Session
from db import SessionLocal, Candidate

# Candidate data
candidates = [
    {
        "name": "Jane Doe",
        "about": "Frontend engineer with focus on dashboards and UI libraries.",
        "skills": ["React", "Next.js", "Tailwind"],
        "rate": 22,
        "timezone": "UTC+1",
        "years_exp": 3,
        "last_active_days": 5,
        "github_url": "https://github.com/jane"
    },
    {
        "name": "Ali Ahmed",
        "about": "Fullstack developer with Node.js and GraphQL experience.",
        "skills": ["React", "Node.js", "GraphQL", "TypeScript"],
        "rate": 28,
        "timezone": "UTC+0",
        "years_exp": 4,
        "last_active_days": 10,
        "github_url": "https://github.com/ali"
    },
    {
        "name": "Sara Lee",
        "about": "Frontend dev specializing in Next.js and animations.",
        "skills": ["React", "Next.js", "TypeScript", "Tailwind"],
        "rate": 25,
        "timezone": "UTC+2",
        "years_exp": 2,
        "last_active_days": 7,
        "github_url": "https://github.com/sara"
    },
    {
        "name": "Maria Gonzalez",
        "about": "Dashboard expert with D3.js for charts and data visualization.",
        "skills": ["React", "D3", "Charts", "Next.js"],
        "rate": 30,
        "timezone": "UTC+1",
        "years_exp": 5,
        "last_active_days": 2,
        "github_url": "https://github.com/maria"
    },
    {
        "name": "Omar Farouk",
        "about": "Backend engineer with FastAPI and PostgreSQL.",
        "skills": ["Python", "FastAPI", "PostgreSQL"],
        "rate": 20,
        "timezone": "UTC+3",
        "years_exp": 3,
        "last_active_days": 15,
        "github_url": "https://github.com/omar"
    },
    {
        "name": "Zoe Kim",
        "about": "React + GraphQL engineer, strong with Apollo client.",
        "skills": ["React", "GraphQL", "Apollo"],
        "rate": 27,
        "timezone": "UTC+9",
        "years_exp": 4,
        "last_active_days": 3,
        "github_url": "https://github.com/zoe"
    },
    {
        "name": "Diego Santos",
        "about": "Fullstack dev with Node.js and Express, loves building APIs.",
        "skills": ["Node.js", "Express", "PostgreSQL"],
        "rate": 23,
        "timezone": "UTC-3",
        "years_exp": 3,
        "last_active_days": 6,
        "github_url": "https://github.com/diego"
    },
    {
        "name": "Amine Yacine",
        "about": "Frontend + backend dev, works with Next.js and MongoDB.",
        "skills": ["React", "Next.js", "Node.js", "MongoDB"],
        "rate": 24,
        "timezone": "UTC+1",
        "years_exp": 2,
        "last_active_days": 9,
        "github_url": "https://github.com/amine"
    },
    {
        "name": "Aisha Khan",
        "about": "Specialist in D3.js charts, graphs, and interactive data viz.",
        "skills": ["D3", "Charts", "React"],
        "rate": 21,
        "timezone": "UTC+2",
        "years_exp": 2,
        "last_active_days": 4,
        "github_url": "https://github.com/aisha"
    },
    {
        "name": "Luka Petrović",
        "about": "React + TypeScript + GraphQL engineer with enterprise apps.",
        "skills": ["React", "TypeScript", "GraphQL"],
        "rate": 26,
        "timezone": "UTC+2",
        "years_exp": 5,
        "last_active_days": 1,
        "github_url": "https://github.com/luka"
    }
]

# Insert candidates
def seed():
    db: Session = SessionLocal()
    for cand in candidates:
        obj = Candidate(
            id=str(uuid.uuid4()),
            name=cand["name"],
            about=cand["about"],
            skills=cand["skills"],
            rate=cand["rate"],
            timezone=cand["timezone"],
            years_exp=cand["years_exp"],
            last_active_days=cand["last_active_days"],
            github_url=cand["github_url"]
        )
        db.add(obj)
    db.commit()
    db.close()
    print(f"✅ Inserted {len(candidates)} candidates into the DB.")

if __name__ == "__main__":
    seed()
