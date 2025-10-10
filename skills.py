# skills.py
from __future__ import annotations
from typing import Iterable, List, Set
import re
from rapidfuzz import process, fuzz

# Canonical skill names we care about
CANONICAL_SKILLS: Set[str] = {
    # backend / data
    "python", "fastapi", "django", "rest", "graphql",
    "postgresql", "docker", "ci/cd", "aws", "s3", "ec2",
    "airflow", "spark", "emr", "etl", "dbt", "bigquery", "gcp",
    # frontend
    "react", "typescript", "tailwind", "vite", "next.js", "css", "css modules",
}

# Synonym ??? canonical
SYNONYMS = {
    "postgres": "postgresql",
    "postgre": "postgresql",
    "postgre sql": "postgresql",
    "postgre-sql": "postgresql",
    "psql": "postgresql",

    "rest api": "rest",
    "rest apis": "rest",

    "ec2": "aws",
    "amazon ec2": "aws",
    "aws ec2": "aws",

    "s3 bucket": "s3",

    "ci cd": "ci/cd",
    "ci-cd": "ci/cd",
    "cicd": "ci/cd",

    "js": "javascript",  # in case you add javascript later
    "nextjs": "next.js",
    "css module": "css modules",
}

TOKEN_SPLIT = re.compile(r"[^a-zA-Z0-9\+\#\.\-/]+")

def _normalize_token(tok: str) -> str:
    t = tok.strip().lower()
    if t in SYNONYMS:
        return SYNONYMS[t]
    return t

def normalize_terms(terms: Iterable[str]) -> List[str]:
    out = []
    for t in terms:
        n = _normalize_token(t)
        if n in CANONICAL_SKILLS:
            out.append(n)
        else:
            # fuzzy fallback to closest canonical if confident
            best = process.extractOne(
                n, CANONICAL_SKILLS, scorer=fuzz.WRatio, score_cutoff=90
            )
            if best:
                out.append(best[0])
    # de-dup preserving order
    seen = set()
    uniq = []
    for s in out:
        if s not in seen:
            uniq.append(s); seen.add(s)
    return uniq

def extract_skills(text: str) -> List[str]:
    if not text:
        return []
    raw = TOKEN_SPLIT.split(text.lower())
    raw = [r for r in raw if r and len(r) <= 32]
    return normalize_terms(raw)
