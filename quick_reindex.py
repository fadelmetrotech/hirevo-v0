# quick_reindex.py  — minimal DB -> Qdrant indexer (hashing vectors, no model downloads)
from __future__ import annotations
import json, sqlite3, hashlib, sys
from typing import List
import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams
from qdrant_client.models import PointStruct

DIM = 384

def hash_embed(text: str) -> List[float]:
    v = np.zeros(DIM, dtype=np.float32)
    for tok in (text or "").lower().split():
        h = hashlib.sha256(tok.encode()).digest()
        idx = int.from_bytes(h[:8], "little") % DIM
        val = 1.0 + (int.from_bytes(h[8:12], "little") % 1000) / 1000.0
        v[idx] += val
    n = float(np.linalg.norm(v))
    if n > 0:
        v /= n
    return v.tolist()

def ensure_col(client: QdrantClient, name: str):
    try:
        cols = client.get_collections()
        if any(c.name == name for c in cols.collections):
            return
    except Exception:
        pass
    client.create_collection(
        collection_name=name,
        vectors_config=VectorParams(size=DIM, distance=Distance.COSINE),
        on_disk_payload=True,
    )

def to_list(x):
    if x is None: return []
    if isinstance(x, list): return [str(s).strip().lower() for s in x if str(s).strip()]
    s = str(x)
    try:
        v = json.loads(s)
        if isinstance(v, list): return [str(t).strip().lower() for t in v if str(t).strip()]
    except Exception:
        pass
    s2 = s.strip("{}[]()")
    return [p.strip().lower() for p in s2.split(",") if p.strip()]

def main(db_path="tiny_matcher.db", url="http://127.0.0.1:6333", jobs="jobs", cands="candidates"):
    conn = sqlite3.connect(db_path); conn.row_factory = sqlite3.Row
    client = QdrantClient(url=url, prefer_grpc=False)
    ensure_col(client, jobs); ensure_col(client, cands)

    # Jobs
    rows = conn.execute("SELECT * FROM jobs").fetchall()
    jpoints = []
    for r in rows:
        rid = str(r["id"])
        title = (r["title"] or r.get("role_title") or "").strip()
        desc = (r["description"] or "").strip()
        tz = (r.get("timezone") or "").strip()
        skills = to_list(r.get("skills_required") or r.get("skills"))
        text = " | ".join([p for p in [title, tz, desc, "skills: " + ", ".join(skills)] if p])
        payload = {"id": rid, "title": title, "skills": skills, "timezone": tz, "description": desc}
        jpoints.append(PointStruct(id=rid, vector=hash_embed(text), payload=payload))
    if jpoints: client.upsert(collection_name=jobs, points=jpoints)

    # Candidates
    rows = conn.execute("SELECT * FROM candidates").fetchall()
    cpoints = []
    for r in rows:
        rid = str(r["id"])
        name = (r["name"] or "").strip()
        about = (r.get("about") or "").strip()
        resume = (r.get("resume_text") or "").strip()
        tz = (r.get("timezone") or "").strip()
        skills = to_list(r.get("skills"))
        text = " | ".join([p for p in [name, tz, "skills: " + ", ".join(skills), about, resume] if p])
        payload = {"id": rid, "name": name, "skills": skills, "about": about, "resume_text": resume, "timezone": tz}
        cpoints.append(PointStruct(id=rid, vector=hash_embed(text), payload=payload))
    if cpoints: client.upsert(collection_name=cands, points=cpoints)

    try:
        jc = client.count(collection_name=jobs, exact=True).count
        cc = client.count(collection_name=cands, exact=True).count
        print(f"[qdrant] counts -> {jobs}: {jc} | {cands}: {cc}")
    except Exception:
        print("[qdrant] count not available, but upsert executed.")

if __name__ == "__main__":
    # Allow overriding args: db, url, jobs_collection, candidates_collection
    db = sys.argv[1] if len(sys.argv) > 1 else "tiny_matcher.db"
    url = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:6333"
    jobs = sys.argv[3] if len(sys.argv) > 3 else "jobs"
    cands = sys.argv[4] if len(sys.argv) > 4 else "candidates"
    main(db, url, jobs, cands)
