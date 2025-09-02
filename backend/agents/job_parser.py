import re
from typing import Dict, List

SKILL_DICT = [
    "React","Next.js","TypeScript","JavaScript","Tailwind","GraphQL","Apollo",
    "Node.js","Express","Python","Django","FastAPI","PostgreSQL","MongoDB","D3","Charts"
]

def normalize(text: str): return re.sub(r"[^a-z0-9\+\.\# ]"," ", text.lower())

def extract_skills(text: str) -> List[str]:
    t = " " + normalize(text) + " "
    out = []
    for s in SKILL_DICT:
        pat = " " + s.lower() + " "
        if pat in t:
            out.append(s)
    # small heuristics
    if "graphql" in t and "Apollo" not in out: out.append("Apollo")
    return sorted(set(out))[:8]

def infer_seniority(text: str) -> str:
    t = normalize(text)
    if re.search(r"\b(senior|5\+|lead)\b", t): return "senior"
    if re.search(r"\b(mid|2\+|3\+)\b", t): return "mid"
    return "junior"

def parse_job_text(raw: str, default_tz="UTC+1") -> Dict:
    skills = extract_skills(raw)
    seniority = infer_seniority(raw)
    budget = None
    m = re.search(r"\$(\d+)[^\d]+(\d+)", raw.replace(",",""))
    if m:
        budget = [int(m.group(1)), int(m.group(2))]
    return {
        "role_title": "Parsed Role",
        "description": raw[:800],
        "skills_required": skills if skills else ["React","TypeScript"],
        "must_have": [],
        "nice_to_have": [],
        "timezone": default_tz,
        "budget_range": budget or [1000, 2500],
        "inferred_seniority": seniority
    }
