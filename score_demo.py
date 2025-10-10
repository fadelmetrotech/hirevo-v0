import json
from pathlib import Path
from typing import List, Dict, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ---------- load seed data ----------
jobs = json.loads(Path("data/jobs.json").read_text(encoding="utf-8"))
cands = json.loads(Path("data/candidates.json").read_text(encoding="utf-8"))
job = jobs[0]

def job_text(j: Dict) -> str:
    return f"{j['role_title']} {j['description']} skills: {', '.join(j['skills_required'])}"

def cand_text(c: Dict) -> str:
    return f"{c['about']} skills: {', '.join(c['skills'])}"

# ---------- text similarity (TF???IDF) ----------
texts = [job_text(job)] + [cand_text(c) for c in cands]
vec = TfidfVectorizer().fit_transform(texts)
J = vec[0:1]
C = vec[1:]
skill_sims = cosine_similarity(J, C)[0]  # array per candidate

def recency_score(days:int) -> float:
    # 0..180 days linear decay
    return max(0.0, min(1.0, 1 - days/180))

def rate_fit(budget: Tuple[int,int], rate: int) -> float:
    low, high = budget
    if rate <= high: return 1.0
    # penalty if over budget
    return max(0.0, 1 - (rate - high)/max(1.0, high))

def tz_overlap(tz_job:str, tz_cand:str) -> float:
    def tz_to_int(t: str) -> int:
        # "UTC+1" -> 1, "UTC-2" -> -2
        t = t.replace("UTC","")
        return int(t)
    diff = abs(tz_to_int(tz_job) - tz_to_int(tz_cand))
    # 8h workable window, lose 1h per tz step
    return max(0.0, min(1.0, (8 - diff) / 8))

W = dict(skill=0.40, recency=0.20, seniority=0.15, rate=0.15, tz=0.10)

def score(idx:int, c:Dict):
    s_skill = float(skill_sims[idx])                  # 0..1
    s_rec   = recency_score(c.get("last_active_days",30))
    s_sen   = min(1.0, c.get("years_exp",0)/3)        # 3y = full
    s_rate  = rate_fit(job["budget_range"], c.get("rate",0))
    s_tz    = tz_overlap(job["timezone"], c.get("timezone","UTC+0"))
    total = 100*(W["skill"]*s_skill + W["recency"]*s_rec + W["seniority"]*s_sen + W["rate"]*s_rate + W["tz"]*s_tz)
    overlap = set(job["skills_required"]) & set(c["skills"])
    reasons = [
        f"Overlap skills: {', '.join(sorted(overlap)) or 'none'}",
        f"Text similarity {s_skill:.2f}",
        f"Recent activity {c.get('last_active_days',0)}d",
        f"Years exp {c.get('years_exp',0)}",
        f"Rate {c.get('rate',0)} vs budget {job['budget_range']}",
        f"TZ overlap {s_tz:.2f}"
    ]
    return total, reasons

ranked = []
for i, c in enumerate(cands):
    s, reasons = score(i, c)
    ranked.append((s, c, reasons))
ranked.sort(key=lambda x: x[0], reverse=True)

print("Top matches:\n")
for s, c, reasons in ranked:
    print(f"{c['name']}: {s:.1f}")
    for r in reasons: print("  -", r)
    print("  - Proof:", c.get("github_url",""))
    print()
