from typing import Dict

def negotiate(job: Dict, cand: Dict) -> Dict:
    low, high = job.get("budget_range",[0,0])
    rate = cand.get("rate",0)
    tzj, tzc = job.get("timezone","UTC+0"), cand.get("timezone","UTC+0")

    offer = rate
    notes = []
    # if over budget, propose midpoint if close; else max budget
    if rate > high:
        gap = rate - high
        if gap <= high * 0.2:
            offer = (high + rate)//2
            notes.append("Proposed midpoint between candidate rate and budget max.")
        else:
            offer = high
            notes.append("Proposed max budget; rate is significantly higher.")
    elif rate < low:
        offer = max(rate, low)
        notes.append("Raised to budget minimum to be fair.")
    else:
        notes.append("Rate within budget; accept as-is.")

    # timezone compromise
    def to_int(t): return int(t.replace("UTC",""))
    tz_diff = abs(to_int(tzj) - to_int(tzc))
    if tz_diff > 2:
        notes.append("Suggest 2h overlap window or async handoff to mitigate TZ.")
    else:
        notes.append("Timezone overlap is fine.")

    return {"proposed_rate": int(offer), "notes": notes}
