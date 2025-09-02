from typing import Dict, List

def simulate_delivery(job: Dict, cand: Dict) -> Dict:
    base_weeks = 4
    speed = 1.0
    risks: List[str] = []

    # simple speed rules
    if "Next.js" in cand.get("skills",[]): speed *= 0.9
    if cand.get("years_exp",0) < 2: risks.append("junior-speed risk")
    if cand.get("rate",0) > job.get("budget_range",[0,999999])[1]: risks.append("budget negotiation")
    if "Charts" in job.get("skills_required",[]) and "D3" not in cand.get("skills",[]): risks.append("charts learning curve")

    milestones = ["UI scaffolding","API wiring","Charts/Dashboards","Polish & QA"]
    return {
        "eta_weeks": round(base_weeks * speed, 1),
        "milestones": milestones,
        "risks": risks
    }
