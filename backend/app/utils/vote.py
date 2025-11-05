"""
Vote validation logic
"""
from typing import Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import Vote
from datetime import datetime, timedelta

def validate_vote(db: Session, device_token: str, candidate_id: int) -> Dict[str, Any]:
    """
    Validate vote constraints:
    - Has device already voted for this candidate?
    - How many total votes has this device cast?
    Returns dict with 'valid', 'error', 'code', 'votes_remaining' keys
    """
    existing_vote = db.query(Vote).filter(
        Vote.device_token == device_token,
        Vote.candidate_id == candidate_id
    ).first()
    
    if existing_vote:
        return {
            "valid": False,
            "error": "Already voted for this candidate",
            "code": "DUPLICATE_VOTE",
            "votes_remaining": None
        }
    
    total_votes = db.query(func.count(Vote.id)).filter(
        Vote.device_token == device_token
    ).scalar() or 0
    
    from app.config import settings
    if total_votes >= settings.MAX_VOTES_PER_DEVICE:
        return {
            "valid": False,
            "error": "Maximum votes per device exceeded",
            "code": "VOTE_LIMIT_EXCEEDED",
            "requires_verification": True,
            "votes_remaining": 0
        }
    
    votes_remaining = settings.MAX_VOTES_PER_DEVICE - total_votes
    
    return {
        "valid": True,
        "votes_remaining": votes_remaining
    }

