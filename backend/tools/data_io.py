from pathlib import Path
import json

JOBS_FILE = Path("data/jobs.json")
CANDS_FILE = Path("data/candidates.json")

def load_jobs(): return json.loads(JOBS_FILE.read_text(encoding="utf-8"))
def load_cands(): return json.loads(CANDS_FILE.read_text(encoding="utf-8"))
