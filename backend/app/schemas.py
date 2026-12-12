from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------
class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: Optional[str]
    token_balance: int
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Tokens ----------
class TokenBalanceOut(BaseModel):
    balance: int


class TokenTransactionOut(BaseModel):
    id: str
    amount: int
    reason: str
    balance_after: int
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Resume ----------
class ResumeOut(BaseModel):
    id: str
    source: str
    parsed_content: Optional[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


class ResumeGenerateRequest(BaseModel):
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    summary: Optional[str] = None
    skills: List[str] = []
    experience: List[Dict[str, Any]] = []  # [{title, company, duration, bullets:[...]}]
    education: List[Dict[str, Any]] = []   # [{degree, school, year}]
    projects: List[Dict[str, Any]] = []    # [{name, description}]


class ResumeAnalyzeRequest(BaseModel):
    resume_id: str
    job_description: str


class ResumeAnalysisOut(BaseModel):
    id: str
    ats_score: float
    feedback: Dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Interview ----------
class InterviewStartRequest(BaseModel):
    type: str = Field(pattern="^(chat|video)$")
    role_target: str
    resume_id: Optional[str] = None


class InterviewAnswerRequest(BaseModel):
    interview_id: str
    answer: str


class InterviewTurnOut(BaseModel):
    interview_id: str
    question: Optional[str]
    status: str
    turn_feedback: Optional[Dict[str, Any]] = None
    final_score: Optional[float] = None


class InterviewOut(BaseModel):
    id: str
    type: str
    role_target: Optional[str]
    status: str
    transcript: List[Dict[str, Any]]
    final_score: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True
