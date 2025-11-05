"""
Candidate name normalization and validation utilities
"""
import re
from typing import Optional
from sqlalchemy.orm import Session
from app.database import Candidate

def normalize_candidate_name(name: str) -> str:
    """
    Normalize candidate name for matching
    - Trim whitespace
    - Convert to lowercase
    - Remove special characters (keep letters, spaces, hyphens)
    - Collapse multiple spaces
    """
    if not name:
        return ""
    
    normalized = name.strip()
    normalized = normalized.lower()
    normalized = re.sub(r'[^a-z\s\-\']', '', normalized)
    normalized = normalized.replace("'", "")
    normalized = re.sub(r'\s+', ' ', normalized)
    normalized = normalized.strip()
    
    return normalized

def validate_candidate(db: Session, normalized_last_name: str) -> Optional[Candidate]:
    """
    Validate that candidate exists and is active
    Returns Candidate object if valid, None otherwise
    """
    candidate = db.query(Candidate).filter(
        Candidate.normalized_last_name == normalized_last_name,
        Candidate.is_active == True
    ).first()
    
    return candidate

