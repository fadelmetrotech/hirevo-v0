from collections import defaultdict
from typing import List, Dict

def audit_by_timezone(matches: List[Dict]) -> Dict:
    groups = defaultdict(list)
    for m in matches:
        tz = m.get("profile",{}).get("timezone") or m.get("timezone") or "UNK"
        groups[tz].append(m["score"])
    avgs = {k: (sum(v)/len(v)) for k,v in groups.items() if v}
    if not avgs: 
        return {"pass": True, "disparity": 0.0, "avgs": {}}
    mx, mn = max(avgs.values()), min(avgs.values())
    disparity = 0.0 if mx == 0 else (mx - mn) / mx
    return {"pass": disparity <= 0.05, "disparity": round(disparity,3), "avgs": avgs}
