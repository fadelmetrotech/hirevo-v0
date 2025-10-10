from typing import List, Optional, Dict
from pydantic import BaseModel, Field


class JobCreate(BaseModel):
    title: str
    description: str
    role_title: Optional[str] = None
    skills_required: Optional[List[str]] = None
    timezone: Optional[str] = None
    budget_min: Optional[int] = None
    budget_max: Optional[int] = None


class JobOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    role_title: Optional[str] = None
    skills_required: Optional[List[str]] = None
    timezone: Optional[str] = None
    budget_min: Optional[int] = None
    budget_max: Optional[int] = None


class CandidateCreate(BaseModel):
    name: str
    email: Optional[str] = None
    job_id: Optional[int] = None
    skills: Optional[List[str]] = None
    resume_text: Optional[str] = None
    about: Optional[str] = None
    rate: Optional[int] = None
    years_exp: Optional[int] = None
    last_active_days: Optional[int] = None
    timezone: Optional[str] = None
    github_url: Optional[str] = None


class CandidateOut(BaseModel):
    id: int
    name: str
    email: Optional[str] = None
    job_id: Optional[int] = None
    skills: Optional[List[str]] = None
    resume_text: Optional[str] = None
    about: Optional[str] = None
    rate: Optional[int] = None
    years_exp: Optional[int] = None
    last_active_days: Optional[int] = None
    timezone: Optional[str] = None
    github_url: Optional[str] = None


class MatchResult(BaseModel):
    candidate_id: Optional[int] = None
    job_id: Optional[int] = None
    similarity_score: float
    cross_encoder_score: Optional[float] = None
    skill_match_score: Optional[float] = None
    timezone_compatibility: Optional[float] = None
    budget_compatibility: Optional[float] = None
    fairness_score: Optional[float] = None
    negotiation_suggestions: Optional[Dict] = None
    payload: Optional[Dict] = None


class MatchResponse(BaseModel):
    matches: List[MatchResult]
    total_count: int
    agents_used: List[str]
