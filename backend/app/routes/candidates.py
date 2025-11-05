"""
Candidates API endpoints
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List

from app.database import get_db, Candidate

router = APIRouter()

class CandidateResponse(BaseModel):
    id: int
    firstName: str
    lastName: str

class CandidatesListResponse(BaseModel):
    candidates: List[CandidateResponse]

@router.get("/candidates", response_model=CandidatesListResponse)
async def get_candidates(db: Session = Depends(get_db)):
    """
    Retrieve list of valid candidates
    """
    candidates = db.query(Candidate).filter(Candidate.is_active == True).all()
    
    return CandidatesListResponse(
        candidates=[
            CandidateResponse(
                id=c.id,
                firstName=c.first_name,
                lastName=c.last_name
            )
            for c in candidates
        ]
    )

