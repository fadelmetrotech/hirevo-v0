from typing import Dict, List, Tuple
import numpy as np
from backend.tools.vectorizing import embed, cosine, rerank_model

W = dict(skill=0.45, recency=0.15, seniority=0.15, rate=0.15, tz=0.10)

def job_text(job: Dict) -> str:
    return f"{job['role_title']} {job['description']} skills: {', '.join(job['skills_required'])}"

def cand_text(c: Dict) -> str:
    return f"{c['about']} skills: {', '.join(c['skills'])}"

def recency_score(days: int) -> float:
    return max(0.0, min(1.0, 1 - days/180))

def rate_fit(budget: Tuple[int,int], rate: int) -> float:
    low, high = budget
    if rate <= high: return 1.0
    return max(0.0, 1 - (rate - high)/max(1.0, high))

def tz_overlap(tj: str, tc: str) -> float:
    def to_int(t: str): return int(t.replace("UTC",""))
    diff = abs(to_int(tj) - to_int(tc))
    return max(0.0, min(1.0, (8 - diff)/8))

def score_job_candidates(job: Dict, candidates: List[Dict], top_k:int=5) -> List[Dict]:
    # 1) semantic similarity (embeddings)
    j_vec = embed([job_text(job)])[0]
    c_vecs = embed([cand_text(c) for c in candidates])
    sims = [cosine(j_vec, v) for v in c_vecs]

    # 2) re-rank top50 with cross-encoder
    top_idx = np.argsort(sims)[::-1][:min(50, len(candidates))]
    pairs = [(job_text(job), cand_text(candidates[i])) for i in top_idx]
    rr = rerank_model().predict(pairs)
    order = [top_idx[i] for i in np.argsort(rr)[::-1]]

    # 3) combine with structured signals
    results = []
    for i in order:
        c = candidates[i]
        s_skill = float(sims[i])
        s_rec   = recency_score(c.get("last_active_days",30))
        s_sen   = min(1.0, c.get("years_exp",0)/3)
        s_rate  = rate_fit(job["budget_range"], c.get("rate",0))
        s_tz    = tz_overlap(job["timezone"], c.get("timezone","UTC+0"))
        total = 100*(W["skill"]*s_skill + W["recency"]*s_rec + W["seniority"]*s_sen + W["rate"]*s_rate + W["tz"]*s_tz)
        overlap = sorted(set(job["skills_required"]) & set(c["skills"]))
        results.append({
            "profile_id": c["id"],
            "name": c["name"],
            "score": round(total,1),
            "reasons": [
                f"Overlap: {', '.join(overlap) or 'none'}",
                f"Semantic sim {s_skill:.2f}",
                f"Recent {c.get('last_active_days',0)}d",
                f"Exp {c.get('years_exp',0)}y",
                f"Rate {c.get('rate',0)} vs {job['budget_range']}",
                f"TZ overlap {s_tz:.2f}"
            ],
            "proof": [c.get("github_url","")]
        })
        if len(results) >= top_k: break
    return results
