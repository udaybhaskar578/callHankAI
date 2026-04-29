from pydantic import BaseModel
from typing import Optional


class DispatchRequest(BaseModel):
    transcript: str
    customer_call_id: str
    customer_phone: str


class DispatchResponse(BaseModel):
    job_id: int
    handyman_phone: str
    handyman_name: str
    briefing: str


class NextCandidateRequest(BaseModel):
    job_id: int


class NextCandidateResponse(BaseModel):
    handyman_phone: Optional[str] = None
    handyman_name: Optional[str] = None
    briefing: Optional[str] = None
    exhausted: Optional[bool] = None
