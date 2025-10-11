# services/api/app/schemas.py
from typing import List, Optional
from pydantic import BaseModel

class Reason(BaseModel):
    label: str
    weight: float

class MatchOut(BaseModel):
    id: str
    score: float
    reasons: List[Reason] = []
    counterpart_id: str
    counterpart_title: Optional[str] = None
    counterpart_name: Optional[str] = None

class MatchListOut(BaseModel):
    items: List[MatchOut]
