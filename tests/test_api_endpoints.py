from __future__ import annotations

from fastapi.testclient import TestClient
from app import app
import pytest
import qdrantclient as qc

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data.get("status") == "ok"

@pytest.mark.skipif(not qc.is_ready(), reason="Qdrant not reachable")
def test_jobs_match_endpoints():
    # Create a job
    jr = client.post(
        "/jobs",
        json={
            "title": "Backend Dev",
            "description": "Python FastAPI PostgreSQL",
        },
    )
    assert jr.status_code == 200
    job = jr.json()
    assert job["id"]

    # Match jobs by text using limit
    mr = client.get("/match/text/jobs", params={"query": "fast api backend", "limit": 2})
    assert mr.status_code == 200
    data = mr.json()
    assert isinstance(data.get("matches"), list)
    assert isinstance(data.get("total_count"), int)

    # Match jobs by text using top_k alias
    mr2 = client.get("/match/text/jobs", params={"query": "fast api backend", "top_k": 1})
    assert mr2.status_code == 200
    data2 = mr2.json()
    assert isinstance(data2.get("matches"), list)
    assert isinstance(data2.get("total_count"), int)

@pytest.mark.skipif(not qc.is_ready(), reason="Qdrant not reachable")
def test_candidates_match_endpoints():
    # Create a candidate
    cr = client.post(
        "/candidates",
        json={
            "name": "Sara",
            "skills": ["React", "Next.js", "TypeScript"],
            "resume_text": "React Next.js TypeScript",
        },
    )
    assert cr.status_code == 200
    cand = cr.json()
    assert cand["id"]

    # Match candidates by text using limit
    mr = client.get("/match/text/candidates", params={"query": "react nextjs", "limit": 3})
    assert mr.status_code == 200
    data = mr.json()
    assert isinstance(data.get("matches"), list)
    assert isinstance(data.get("total_count"), int)

    # Match candidates by text using top_k alias
    mr2 = client.get("/match/text/candidates", params={"query": "react nextjs", "top_k": 2})
    assert mr2.status_code == 200
    data2 = mr2.json()
    assert isinstance(data2.get("matches"), list)
    assert isinstance(data2.get("total_count"), int)
