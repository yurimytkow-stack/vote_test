# Implement monorepo design with FastAPI
_Exported on 11/5/2025 at 12:47:55 GMT+2 from Cursor (2.0.34)_

---

**User**

 Now you need to implement the design according to the developed design. It will be a monorepo (Python+React). FastAPI, SQLLite

---

**Cursor**


Reviewing DESIGN.md to understand the requirements.



Creating the initial todo list and starting implementation.



Creating the monorepo structure and implementing the backend and frontend.


```python
"""
FastAPI application for America's Got Talent Voting System
"""
from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn
from typing import Optional

from app.database import init_db, get_db
from app.routes import votes, candidates, verification
from app.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup"""
    init_db()
    yield

app = FastAPI(
    title="America's Got Talent Voting API",
    description="Secure voting system with fraud detection",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(votes.router, prefix="/api", tags=["votes"])
app.include_router(candidates.router, prefix="/api", tags=["candidates"])
app.include_router(verification.router, prefix="/api", tags=["verification"])

@app.get("/")
async def root():
    return {"message": "America's Got Talent Voting API", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

```

```python
"""
Application configuration
"""
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./voting.db"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Rate limiting
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    RATE_LIMIT_MAX_REQUESTS: int = 10
    
    # Vote limits
    MAX_VOTES_PER_DEVICE: int = 3
    
    # Fraud detection thresholds
    FRAUD_RISK_SCORE_CAPTCHA: int = 40
    FRAUD_RISK_SCORE_SMS: int = 70
    
    # Verification
    SMS_CODE_EXPIRY_MINUTES: int = 10
    SMS_CODE_MAX_ATTEMPTS: int = 3
    
    # CAPTCHA (mock for development)
    CAPTCHA_SECRET_KEY: str = "mock-secret-key"
    CAPTCHA_SITE_KEY: str = "mock-site-key"
    
    # SMS Provider (mock for development)
    SMS_PROVIDER_API_KEY: str = "mock-sms-api-key"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()

```

```python
"""
Database setup and models
"""
from sqlalchemy import create_engine, Column, String, Integer, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import func
from datetime import datetime
import uuid

from app.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False}  # SQLite specific
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class Vote(Base):
    __tablename__ = "votes"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    device_token = Column(String, nullable=False, index=True)
    device_fingerprint_hash = Column(String(64), nullable=False, index=True)
    candidate_id = Column(Integer, nullable=False, index=True)
    ip_address = Column(String(45), nullable=False, index=True)
    user_agent = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    is_verified = Column(Boolean, default=False)
    verification_type = Column(String(20))

class DeviceToken(Base):
    __tablename__ = "device_tokens"
    
    token = Column(String, primary_key=True)
    device_fingerprint_hash = Column(String(64), nullable=False, unique=True, index=True)
    ip_address = Column(String(45))
    first_seen = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_seen = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    total_votes = Column(Integer, default=0)
    is_blocked = Column(Boolean, default=False)
    block_reason = Column(String(255))

class Candidate(Base):
    __tablename__ = "candidates"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    normalized_last_name = Column(String(100), nullable=False, unique=True, index=True)
    is_active = Column(Boolean, default=True)

class RateLimitLog(Base):
    __tablename__ = "rate_limit_log"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ip_address = Column(String(45), nullable=False, index=True)
    endpoint = Column(String(100), nullable=False)
    request_count = Column(Integer, default=1)
    window_start = Column(DateTime, nullable=False, index=True)
    window_end = Column(DateTime, nullable=False)

class SMSVerification(Base):
    __tablename__ = "sms_verifications"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    device_token = Column(String, nullable=False, index=True)
    phone_number = Column(String(20), nullable=False)
    verification_code = Column(String(6), nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    is_verified = Column(Boolean, default=False)
    attempts = Column(Integer, default=0)
    candidate_last_name = Column(String(100))

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    
    # Seed candidates if table is empty
    db = SessionLocal()
    try:
        if db.query(Candidate).count() == 0:
            # Seed some sample candidates
            candidates = [
                Candidate(first_name="John", last_name="Smith", normalized_last_name="smith"),
                Candidate(first_name="Jane", last_name="Doe", normalized_last_name="doe"),
                Candidate(first_name="Michael", last_name="Johnson", normalized_last_name="johnson"),
                Candidate(first_name="Sarah", last_name="Williams", normalized_last_name="williams"),
            ]
            for candidate in candidates:
                db.add(candidate)
            db.commit()
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

def get_db():
    """Dependency for database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

```

```python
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
    
    # Trim whitespace
    normalized = name.strip()
    
    # Convert to lowercase
    normalized = normalized.lower()
    
    # Remove special characters (keep letters, spaces, hyphens, apostrophes)
    normalized = re.sub(r'[^a-z\s\-\']', '', normalized)
    
    # Handle common variations
    # Remove apostrophes (O'Brien -> obrien)
    normalized = normalized.replace("'", "")
    
    # Collapse multiple spaces to single space
    normalized = re.sub(r'\s+', ' ', normalized)
    
    # Remove leading/trailing spaces again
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

```

```python
"""
Device fingerprinting and token management
"""
import hashlib
import uuid
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.database import DeviceToken
from datetime import datetime

def generate_device_fingerprint(request_data: Dict[str, Any]) -> str:
    """
    Generate device fingerprint hash from request data
    Components: user_agent, screen_resolution, timezone, language, platform
    """
    user_agent = request_data.get("user_agent", "")
    screen_resolution = request_data.get("screen_resolution", "")
    timezone = request_data.get("timezone", "")
    language = request_data.get("language", "")
    platform = request_data.get("platform", "")
    
    # Create fingerprint string
    fingerprint_string = f"{user_agent}|{screen_resolution}|{timezone}|{language}|{platform}"
    
    # Hash using SHA-256
    fingerprint_hash = hashlib.sha256(fingerprint_string.encode()).hexdigest()
    
    return fingerprint_hash

def get_or_create_device_token(
    db: Session,
    device_fingerprint_hash: str,
    ip_address: str
) -> Dict[str, Any]:
    """
    Get existing device token or create new one
    Returns dict with 'token' and 'is_new' keys
    """
    # Check if token exists for this fingerprint
    existing_token = db.query(DeviceToken).filter(
        DeviceToken.device_fingerprint_hash == device_fingerprint_hash
    ).first()
    
    if existing_token:
        # Update last_seen timestamp
        existing_token.last_seen = datetime.utcnow()
        db.commit()
        
        if existing_token.is_blocked:
            return {
                "error": "Device is blocked",
                "token": None,
                "is_new": False
            }
        
        return {
            "token": existing_token.token,
            "is_new": False
        }
    
    # Create new token
    new_token = str(uuid.uuid4())
    
    device_token = DeviceToken(
        token=new_token,
        device_fingerprint_hash=device_fingerprint_hash,
        ip_address=ip_address,
        first_seen=datetime.utcnow(),
        last_seen=datetime.utcnow()
    )
    
    db.add(device_token)
    db.commit()
    
    return {
        "token": new_token,
        "is_new": True
    }

def get_device_token(db: Session, token: str) -> Optional[DeviceToken]:
    """Get device token by token string"""
    return db.query(DeviceToken).filter(DeviceToken.token == token).first()

```

```python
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
    # Check: Has device already voted for this candidate?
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
    
    # Check: How many total votes has this device cast?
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

```

```python
"""
Fraud detection heuristics
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func, distinct
from datetime import datetime, timedelta
from app.database import Vote, RateLimitLog
from app.config import settings

def detect_fraud(
    db: Session,
    device_token: str,
    ip_address: str,
    user_agent: str,
    candidate_id: int
) -> Dict[str, Any]:
    """
    Detect potential fraud based on heuristics
    Returns dict with risk score, factors, and verification requirements
    """
    risk_score = 0
    risk_factors: List[str] = []
    
    # Factor 1: Multiple votes in short time
    five_minutes_ago = datetime.utcnow() - timedelta(minutes=5)
    recent_votes = db.query(func.count(Vote.id)).filter(
        Vote.device_token == device_token,
        Vote.created_at > five_minutes_ago
    ).scalar() or 0
    
    if recent_votes >= 2:
        risk_score += 30
        risk_factors.append("Multiple rapid votes")
    
    # Factor 2: Different IP addresses for same device
    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    ip_history_count = db.query(func.count(distinct(Vote.ip_address))).filter(
        Vote.device_token == device_token,
        Vote.created_at > one_hour_ago
    ).scalar() or 0
    
    if ip_history_count > 1:
        risk_score += 40
        risk_factors.append("IP address changed")
    
    # Factor 3: High request rate from IP
    one_minute_ago = datetime.utcnow() - timedelta(minutes=1)
    ip_requests = db.query(func.sum(RateLimitLog.request_count)).filter(
        RateLimitLog.ip_address == ip_address,
        RateLimitLog.window_start > one_minute_ago
    ).scalar() or 0
    
    if ip_requests > 20:
        risk_score += 25
        risk_factors.append("High IP request rate")
    
    # Factor 4: Suspicious user agent (simple check)
    suspicious_patterns = ["bot", "crawler", "spider", "scraper"]
    if any(pattern in user_agent.lower() for pattern in suspicious_patterns):
        risk_score += 15
        risk_factors.append("Suspicious user agent")
    
    # Factor 5: Multiple device tokens from same IP
    device_tokens_from_ip = db.query(func.count(distinct(Vote.device_token))).filter(
        Vote.ip_address == ip_address,
        Vote.created_at > one_hour_ago
    ).scalar() or 0
    
    if device_tokens_from_ip > 5:
        risk_score += 35
        risk_factors.append("Multiple devices from same IP")
    
    # Determine action based on risk score
    if risk_score >= settings.FRAUD_RISK_SCORE_SMS:
        return {
            "is_high_risk": True,
            "requires_verification": True,
            "verification_type": "SMS",
            "risk_score": risk_score,
            "risk_factors": risk_factors
        }
    elif risk_score >= settings.FRAUD_RISK_SCORE_CAPTCHA:
        return {
            "is_high_risk": True,
            "requires_verification": True,
            "verification_type": "CAPTCHA",
            "risk_score": risk_score,
            "risk_factors": risk_factors
        }
    
    return {
        "is_high_risk": False,
        "requires_verification": False,
        "risk_score": risk_score,
        "risk_factors": risk_factors
    }

```

```python
"""
Rate limiting utilities
"""
from typing import Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from app.database import RateLimitLog
from app.config import settings

def check_rate_limit(db: Session, ip_address: str, endpoint: str) -> Dict[str, Any]:
    """
    Check if request exceeds rate limit
    Returns dict with 'allowed', 'retry_after' keys
    """
    current_time = datetime.utcnow()
    window_start = current_time - timedelta(seconds=settings.RATE_LIMIT_WINDOW_SECONDS)
    
    # Get request count for this IP in current window
    request_count = db.query(func.sum(RateLimitLog.request_count)).filter(
        RateLimitLog.ip_address == ip_address,
        RateLimitLog.endpoint == endpoint,
        RateLimitLog.window_start >= window_start
    ).scalar() or 0
    
    if request_count >= settings.RATE_LIMIT_MAX_REQUESTS:
        # Calculate retry-after
        oldest_request = db.query(func.min(RateLimitLog.window_start)).filter(
            RateLimitLog.ip_address == ip_address,
            RateLimitLog.endpoint == endpoint
        ).scalar()
        
        if oldest_request:
            retry_after = int((oldest_request + timedelta(seconds=settings.RATE_LIMIT_WINDOW_SECONDS) - current_time).total_seconds())
            retry_after = max(0, retry_after)
        else:
            retry_after = settings.RATE_LIMIT_WINDOW_SECONDS
        
        return {
            "allowed": False,
            "retry_after": retry_after,
            "reason": "Rate limit exceeded"
        }
    
    # Log this request
    window_end = window_start + timedelta(seconds=settings.RATE_LIMIT_WINDOW_SECONDS)
    rate_limit_log = RateLimitLog(
        ip_address=ip_address,
        endpoint=endpoint,
        request_count=1,
        window_start=window_start,
        window_end=window_end
    )
    db.add(rate_limit_log)
    db.commit()
    
    return {
        "allowed": True
    }

```

```python
"""
Verification utilities for CAPTCHA and SMS
"""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import random
import string
from app.database import SMSVerification
from app.config import settings

def verify_captcha(captcha_token: str) -> bool:
    """
    Verify CAPTCHA token (mock implementation for development)
    In production, this would verify with Google reCAPTCHA or hCaptcha
    """
    # Mock: accept any non-empty token
    # In production: make API call to CAPTCHA provider
    return bool(captcha_token and len(captcha_token) > 0)

def generate_sms_code() -> str:
    """Generate 6-digit SMS verification code"""
    return ''.join(random.choices(string.digits, k=6))

def create_sms_verification(
    db: Session,
    device_token: str,
    phone_number: str,
    candidate_last_name: str
) -> SMSVerification:
    """
    Create SMS verification record and send code
    Returns SMSVerification object
    """
    # Generate verification code
    verification_code = generate_sms_code()
    
    # Set expiry time
    expires_at = datetime.utcnow() + timedelta(minutes=settings.SMS_CODE_EXPIRY_MINUTES)
    
    # Create verification record
    sms_verification = SMSVerification(
        device_token=device_token,
        phone_number=phone_number,
        verification_code=verification_code,
        expires_at=expires_at,
        candidate_last_name=candidate_last_name
    )
    
    db.add(sms_verification)
    db.commit()
    
    # In production, send SMS via provider (Twilio, AWS SNS, etc.)
    # For now, we'll just log it (in development, you might want to return the code)
    print(f"[MOCK SMS] Code for {phone_number}: {verification_code}")
    
    return sms_verification

def verify_sms_code(
    db: Session,
    device_token: str,
    phone_number: str,
    sms_code: str,
    candidate_last_name: str
) -> Dict[str, Any]:
    """
    Verify SMS code
    Returns dict with 'valid' and 'error' keys
    """
    # Find active verification
    sms_verification = db.query(SMSVerification).filter(
        SMSVerification.device_token == device_token,
        SMSVerification.phone_number == phone_number,
        SMSVerification.candidate_last_name == candidate_last_name,
        SMSVerification.is_verified == False,
        SMSVerification.expires_at > datetime.utcnow()
    ).first()
    
    if not sms_verification:
        return {
            "valid": False,
            "error": "Invalid or expired verification code"
        }
    
    # Check attempts
    if sms_verification.attempts >= settings.SMS_CODE_MAX_ATTEMPTS:
        return {
            "valid": False,
            "error": "Maximum verification attempts exceeded"
        }
    
    # Increment attempts
    sms_verification.attempts += 1
    
    # Verify code
    if sms_verification.verification_code != sms_code:
        db.commit()
        return {
            "valid": False,
            "error": "Invalid verification code"
        }
    
    # Mark as verified
    sms_verification.is_verified = True
    db.commit()
    
    return {
        "valid": True
    }

```

```python
"""
Vote API endpoints
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.database import get_db, Vote, DeviceToken
from app.utils.candidate import normalize_candidate_name, validate_candidate
from app.utils.device import generate_device_fingerprint, get_or_create_device_token
from app.utils.vote import validate_vote
from app.utils.fraud import detect_fraud
from app.utils.rate_limit import check_rate_limit
from app.utils.verification import verify_captcha, verify_sms_code

router = APIRouter()

class VoteRequest(BaseModel):
    candidateLastName: str
    deviceToken: Optional[str] = None
    deviceFingerprint: str
    user_agent: Optional[str] = None
    screen_resolution: Optional[str] = None
    timezone: Optional[str] = None
    language: Optional[str] = None
    platform: Optional[str] = None
    verificationToken: Optional[str] = None
    verificationType: Optional[str] = None
    smsCode: Optional[str] = None
    phoneNumber: Optional[str] = None

class VoteResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    deviceToken: Optional[str] = None
    votesRemaining: Optional[int] = None
    error: Optional[str] = None
    code: Optional[str] = None
    requiresVerification: Optional[bool] = None
    verificationType: Optional[str] = None
    riskScore: Optional[int] = None

def get_client_ip(request: Request) -> str:
    """Extract client IP address from request"""
    # Check for forwarded IP (when behind proxy)
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

@router.post("/vote", response_model=VoteResponse)
async def submit_vote(
    vote_request: VoteRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Submit a vote for a contestant
    """
    try:
        # Step 1: Rate limiting check
        ip_address = get_client_ip(request)
        rate_limit_check = check_rate_limit(db, ip_address, "/api/vote")
        if not rate_limit_check.get("allowed"):
            raise HTTPException(
                status_code=429,
                detail={
                    "success": False,
                    "error": "Too many requests. Please try again later.",
                    "code": "RATE_LIMIT_EXCEEDED",
                    "retryAfter": rate_limit_check.get("retry_after", 60)
                }
            )
        
        # Step 2: Validate request body
        if not vote_request.candidateLastName or not vote_request.candidateLastName.strip():
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "Invalid input: candidate last name is required",
                    "code": "INVALID_INPUT"
                }
            )
        
        # Step 3: Normalize candidate name
        normalized_name = normalize_candidate_name(vote_request.candidateLastName)
        
        # Step 4: Validate candidate exists
        candidate = validate_candidate(db, normalized_name)
        if not candidate:
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "Invalid candidate name",
                    "code": "INVALID_CANDIDATE"
                }
            )
        
        # Step 5: Generate/verify device fingerprint
        device_fingerprint_data = {
            "user_agent": vote_request.user_agent or request.headers.get("User-Agent", ""),
            "screen_resolution": vote_request.screen_resolution or "",
            "timezone": vote_request.timezone or "",
            "language": vote_request.language or request.headers.get("Accept-Language", ""),
            "platform": vote_request.platform or ""
        }
        device_fingerprint = generate_device_fingerprint(device_fingerprint_data)
        
        # Use provided fingerprint if available, otherwise use generated one
        fingerprint_to_use = vote_request.deviceFingerprint or device_fingerprint
        
        # Step 6: Get or create device token
        device_token_result = get_or_create_device_token(
            db,
            fingerprint_to_use,
            ip_address
        )
        
        if device_token_result.get("error"):
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": device_token_result["error"],
                    "code": "DEVICE_BLOCKED"
                }
            )
        
        device_token = device_token_result["token"]
        
        # If device token provided in request, verify it matches
        if vote_request.deviceToken and vote_request.deviceToken != device_token:
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": "Device token mismatch",
                    "code": "TOKEN_MISMATCH"
                }
            )
        
        # Step 7: Fraud detection
        user_agent = vote_request.user_agent or request.headers.get("User-Agent", "")
        fraud_check = detect_fraud(
            db,
            device_token,
            ip_address,
            user_agent,
            candidate.id
        )
        
        # Step 8: Verify CAPTCHA/SMS if provided
        if vote_request.verificationToken:
            if fraud_check.get("verification_type") == "CAPTCHA":
                if not verify_captcha(vote_request.verificationToken):
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "success": False,
                            "error": "CAPTCHA verification failed",
                            "code": "VERIFICATION_FAILED"
                        }
                    )
            elif fraud_check.get("verification_type") == "SMS":
                if not vote_request.smsCode or not vote_request.phoneNumber:
                    raise HTTPException(
                        status_code=400,
                        detail={
                            "success": False,
                            "error": "SMS code and phone number required",
                            "code": "MISSING_VERIFICATION"
                        }
                    )
                sms_verification = verify_sms_code(
                    db,
                    device_token,
                    vote_request.phoneNumber,
                    vote_request.smsCode,
                    candidate.last_name
                )
                if not sms_verification.get("valid"):
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "success": False,
                            "error": sms_verification.get("error", "SMS verification failed"),
                            "code": "VERIFICATION_FAILED"
                        }
                    )
        elif fraud_check.get("is_high_risk") and fraud_check.get("requires_verification"):
            # Return 403 with verification requirement
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": "Additional verification required",
                    "code": "VERIFICATION_REQUIRED",
                    "requiresVerification": True,
                    "verificationType": fraud_check.get("verification_type"),
                    "riskScore": fraud_check.get("risk_score")
                }
            )
        
        # Step 9: Validate vote constraints
        vote_validation = validate_vote(db, device_token, candidate.id)
        if not vote_validation.get("valid"):
            if vote_validation.get("requires_verification"):
                raise HTTPException(
                    status_code=403,
                    detail={
                        "success": False,
                        "error": vote_validation.get("error"),
                        "code": vote_validation.get("code"),
                        "requiresVerification": True,
                        "verificationType": "CAPTCHA"
                    }
                )
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": vote_validation.get("error"),
                    "code": vote_validation.get("code")
                }
            )
        
        # Step 10: Record vote
        import uuid
        vote_id = str(uuid.uuid4())
        vote = Vote(
            id=vote_id,
            device_token=device_token,
            device_fingerprint_hash=fingerprint_to_use,
            candidate_id=candidate.id,
            ip_address=ip_address,
            user_agent=user_agent,
            is_verified=fraud_check.get("requires_verification", False),
            verification_type=fraud_check.get("verification_type")
        )
        db.add(vote)
        
        # Step 11: Update device token vote count
        device_token_obj = db.query(DeviceToken).filter(DeviceToken.token == device_token).first()
        if device_token_obj:
            device_token_obj.total_votes += 1
            device_token_obj.last_seen = datetime.utcnow()
        
        db.commit()
        
        # Step 12: Return success
        return VoteResponse(
            success=True,
            message="Vote recorded successfully",
            deviceToken=device_token,
            votesRemaining=vote_validation.get("votes_remaining")
        )
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": "Internal server error",
                "code": "SERVER_ERROR"
            }
        )

```

```python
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

```

```python
"""
Verification API endpoints (CAPTCHA and SMS)
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.utils.verification import create_sms_verification, verify_sms_code, verify_captcha

router = APIRouter()

class CaptchaVerificationRequest(BaseModel):
    captchaToken: str
    deviceToken: str
    candidateLastName: str

class SMSVerificationRequest(BaseModel):
    phoneNumber: str
    deviceToken: str
    candidateLastName: str

class SMSVerificationResponse(BaseModel):
    success: bool
    message: str

class SMSVerifyCodeRequest(BaseModel):
    smsCode: str
    deviceToken: str
    phoneNumber: str
    candidateLastName: str

@router.post("/verify-captcha")
async def verify_captcha_endpoint(
    request: CaptchaVerificationRequest,
    db: Session = Depends(get_db)
):
    """
    Verify CAPTCHA challenge
    """
    is_valid = verify_captcha(request.captchaToken)
    
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": "CAPTCHA verification failed",
                "code": "VERIFICATION_FAILED"
            }
        )
    
    return {
        "success": True,
        "message": "CAPTCHA verified successfully"
    }

@router.post("/verify-sms", response_model=SMSVerificationResponse)
async def request_sms_verification(
    request: SMSVerificationRequest,
    db: Session = Depends(get_db)
):
    """
    Request SMS verification code
    """
    sms_verification = create_sms_verification(
        db,
        request.deviceToken,
        request.phoneNumber,
        request.candidateLastName
    )
    
    return SMSVerificationResponse(
        success=True,
        message="SMS verification code sent"
    )

@router.post("/verify-sms-code")
async def verify_sms_code_endpoint(
    request: SMSVerifyCodeRequest,
    db: Session = Depends(get_db)
):
    """
    Verify SMS code
    """
    verification_result = verify_sms_code(
        db,
        request.deviceToken,
        request.phoneNumber,
        request.smsCode,
        request.candidateLastName
    )
    
    if not verification_result.get("valid"):
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": verification_result.get("error", "SMS verification failed"),
                "code": "VERIFICATION_FAILED"
            }
        )
    
    return {
        "success": True,
        "message": "SMS code verified successfully"
    }

```

```plaintext
fastapi==0.104.1
uvicorn[standard]==0.24.0
sqlalchemy==2.0.23
pydantic==2.5.0
pydantic-settings==2.1.0
python-multipart==0.0.6

```

```python
# Backend app package

```

```python
# Utils package

```

```python
# Routes package

```


Creating the React frontend:


```json
{
  "name": "agt-voting-frontend",
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "axios": "^1.6.2"
  },
  "devDependencies": {
    "@types/react": "^18.2.43",
    "@types/react-dom": "^18.2.17",
    "@vitejs/plugin-react": "^4.2.1",
    "vite": "^5.0.8"
  }
}

```

```javascript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})

```

```html
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>America's Got Talent - Voting</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>

```

```javascriptreact
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)

```

```css
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen',
    'Ubuntu', 'Cantarell', 'Fira Sans', 'Droid Sans', 'Helvetica Neue',
    sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  min-height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
}

#root {
  width: 100%;
  max-width: 500px;
  padding: 20px;
}

```

```javascriptreact
import React, { useState, useEffect } from 'react'
import VotingInterface from './components/VotingInterface'
import './App.css'

function App() {
  return (
    <div className="app">
      <VotingInterface />
    </div>
  )
}

export default App

```

```css
.app {
  width: 100%;
}

```

```javascriptreact
import React, { useState, useEffect, useRef } from 'react'
import { submitVote, generateDeviceFingerprint } from '../services/api'
import './VotingInterface.css'

const VotingInterface = () => {
  const [candidateName, setCandidateName] = useState('')
  const [deviceToken, setDeviceToken] = useState(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState(null)
  const [messageType, setMessageType] = useState(null) // 'success' or 'error'
  const inputRef = useRef(null)

  useEffect(() => {
    // Load device token from localStorage
    const savedToken = localStorage.getItem('deviceToken')
    if (savedToken) {
      setDeviceToken(savedToken)
    }

    // Auto-focus input on mount
    if (inputRef.current) {
      inputRef.current.focus()
    }
  }, [])

  useEffect(() => {
    // Auto-dismiss message after 5 seconds
    if (message) {
      const timer = setTimeout(() => {
        setMessage(null)
        setMessageType(null)
      }, 5000)
      return () => clearTimeout(timer)
    }
  }, [message])

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!candidateName.trim()) {
      showMessage('Please enter a candidate name', 'error')
      return
    }

    if (loading) return

    setLoading(true)
    setMessage(null)
    setMessageType(null)

    try {
      // Generate device fingerprint
      const fingerprint = generateDeviceFingerprint()

      // Submit vote
      const response = await submitVote({
        candidateLastName: candidateName.trim(),
        deviceToken: deviceToken,
        deviceFingerprint: fingerprint,
        user_agent: navigator.userAgent,
        screen_resolution: `${window.screen.width}x${window.screen.height}`,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        language: navigator.language,
        platform: navigator.platform
      })

      if (response.success) {
        showMessage('Vote successfully recorded!', 'success')
        
        // Save device token if provided
        if (response.deviceToken) {
          localStorage.setItem('deviceToken', response.deviceToken)
          setDeviceToken(response.deviceToken)
        }

        // Clear input on success
        setCandidateName('')

        // Re-focus input
        if (inputRef.current) {
          inputRef.current.focus()
        }
      } else {
        showMessage(response.error || 'An error occurred', 'error')
      }
    } catch (error) {
      let errorMessage = 'An error occurred while submitting your vote'
      
      if (error.response) {
        const errorData = error.response.data
        if (typeof errorData === 'object' && errorData.detail) {
          if (typeof errorData.detail === 'object') {
            errorMessage = errorData.detail.error || errorMessage
          } else {
            errorMessage = errorData.detail
          }
        } else if (errorData.error) {
          errorMessage = errorData.error
        }
      } else if (error.message) {
        errorMessage = error.message
      }

      // Handle verification requirements
      if (error.response?.status === 403) {
        const errorData = error.response.data
        if (errorData?.detail?.requiresVerification) {
          const verificationType = errorData.detail.verificationType
          if (verificationType === 'CAPTCHA') {
            errorMessage = 'CAPTCHA verification required. This feature is not yet implemented in the UI.'
          } else if (verificationType === 'SMS') {
            errorMessage = 'SMS verification required. This feature is not yet implemented in the UI.'
          }
        }
      }

      showMessage(errorMessage, 'error')
    } finally {
      setLoading(false)
    }
  }

  const showMessage = (text, type) => {
    setMessage(text)
    setMessageType(type)
  }

  const dismissMessage = () => {
    setMessage(null)
    setMessageType(null)
  }

  return (
    <div className="voting-interface">
      <div className="voting-header">
        <h1>America's Got Talent - Voting</h1>
      </div>

      <form onSubmit={handleSubmit} className="voting-form">
        {message && (
          <div className={`message ${messageType}`}>
            <span className="message-icon">
              {messageType === 'success' ? '✓' : '✗'}
            </span>
            <span className="message-text">{message}</span>
            <button
              type="button"
              className="message-dismiss"
              onClick={dismissMessage}
              aria-label="Dismiss message"
            >
              ×
            </button>
          </div>
        )}

        <div className="form-group">
          <label htmlFor="candidate-name">Enter Contestant's Last Name:</label>
          <input
            ref={inputRef}
            id="candidate-name"
            type="text"
            value={candidateName}
            onChange={(e) => setCandidateName(e.target.value)}
            placeholder="Enter last name"
            maxLength={50}
            disabled={loading}
            autoFocus
          />
        </div>

        <button
          type="submit"
          className="submit-button"
          disabled={loading || !candidateName.trim()}
        >
          {loading ? (
            <>
              <span className="spinner"></span>
              Submitting...
            </>
          ) : (
            'Submit Vote'
          )}
        </button>
      </form>
    </div>
  )
}

export default VotingInterface

```

```css
.voting-interface {
  background: white;
  border-radius: 12px;
  padding: 40px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.voting-header {
  text-align: center;
  margin-bottom: 30px;
}

.voting-header h1 {
  font-size: 28px;
  color: #333;
  font-weight: 600;
}

.voting-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.message {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border-radius: 8px;
  font-size: 14px;
  position: relative;
}

.message.success {
  background-color: #d4edda;
  color: #155724;
  border: 1px solid #c3e6cb;
}

.message.error {
  background-color: #f8d7da;
  color: #721c24;
  border: 1px solid #f5c6cb;
}

.message-icon {
  font-size: 18px;
  font-weight: bold;
}

.message-text {
  flex: 1;
}

.message-dismiss {
  background: none;
  border: none;
  font-size: 24px;
  line-height: 1;
  cursor: pointer;
  color: inherit;
  opacity: 0.6;
  padding: 0;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.message-dismiss:hover {
  opacity: 1;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-group label {
  font-size: 16px;
  font-weight: 500;
  color: #333;
}

.form-group input {
  padding: 12px 16px;
  font-size: 16px;
  border: 2px solid #ddd;
  border-radius: 8px;
  transition: border-color 0.2s;
}

.form-group input:focus {
  outline: none;
  border-color: #667eea;
}

.form-group input:disabled {
  background-color: #f5f5f5;
  cursor: not-allowed;
}

.submit-button {
  padding: 14px 24px;
  font-size: 16px;
  font-weight: 600;
  color: white;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.submit-button:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.submit-button:active:not(:disabled) {
  transform: translateY(0);
}

.submit-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.spinner {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

```

```javascript
import axios from 'axios'
import CryptoJS from 'crypto-js'

const API_BASE_URL = '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
})

/**
 * Generate device fingerprint hash
 */
export function generateDeviceFingerprint() {
  const userAgent = navigator.userAgent
  const screenResolution = `${window.screen.width}x${window.screen.height}`
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone
  const language = navigator.language
  const platform = navigator.platform

  // Create fingerprint string
  const fingerprintString = `${userAgent}|${screenResolution}|${timezone}|${language}|${platform}`

  // Hash using SHA-256
  const fingerprintHash = CryptoJS.SHA256(fingerprintString).toString()

  return fingerprintHash
}

/**
 * Submit a vote
 */
export async function submitVote(voteData) {
  try {
    const response = await api.post('/vote', voteData)
    return response.data
  } catch (error) {
    throw error
  }
}

/**
 * Get list of candidates
 */
export async function getCandidates() {
  try {
    const response = await api.get('/candidates')
    return response.data
  } catch (error) {
    throw error
  }
}

export default api

```

```json
{
  "name": "agt-voting-frontend",
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "axios": "^1.6.2",
    "crypto-js": "^4.2.0"
  },
  "devDependencies": {
    "@types/react": "^18.2.43",
    "@types/react-dom": "^18.2.17",
    "@vitejs/plugin-react": "^4.2.1",
    "vite": "^5.0.8"
  }
}

```

```markdown
# America's Got Talent Voting System

A secure, fraud-resistant voting system built with FastAPI (Python) backend and React frontend in a monorepo structure.

## Project Structure

```
.
├── backend/          # FastAPI backend application
│   ├── app/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── routes/
│   │   └── utils/
│   ├── main.py
│   └── requirements.txt
├── frontend/         # React frontend application
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   └── App.jsx
│   ├── package.json
│   └── vite.config.js
└── DESIGN.md         # Design document

```

## Features

- **Secure Voting**: Device-based vote tracking with fingerprinting
- **Fraud Detection**: Multi-factor risk assessment with CAPTCHA/SMS verification
- **Rate Limiting**: IP-based rate limiting to prevent abuse
- **Vote Constraints**: One vote per candidate per device, max 3 votes per device
- **Simple UI**: Minimal, clean voting interface

## Prerequisites

- Python 3.8+
- Node.js 18+
- npm or yarn

## Setup Instructions

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the backend server:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

## API Endpoints

### POST /api/vote
Submit a vote for a contestant

**Request Body:**
```json
{
  "candidateLastName": "Smith",
  "deviceToken": "uuid-or-null",
  "deviceFingerprint": "hashed-fingerprint",
  "user_agent": "...",
  "screen_resolution": "1920x1080",
  "timezone": "America/New_York",
  "language": "en-US",
  "platform": "Win32"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Vote recorded successfully",
  "deviceToken": "uuid",
  "votesRemaining": 2
}
```

### GET /api/candidates
Get list of valid candidates

### POST /api/verify-captcha
Verify CAPTCHA challenge

### POST /api/verify-sms
Request SMS verification code

### POST /api/verify-sms-code
Verify SMS code

## Database

The application uses SQLite for data storage. The database file (`voting.db`) will be created automatically in the backend directory on first run.

### Sample Candidates

The database is seeded with sample candidates on initialization:
- John Smith
- Jane Doe
- Michael Johnson
- Sarah Williams

## Configuration

Backend configuration can be customized via environment variables or by editing `backend/app/config.py`:

- `DATABASE_URL`: Database connection string
- `RATE_LIMIT_WINDOW_SECONDS`: Rate limiting window size
- `RATE_LIMIT_MAX_REQUESTS`: Maximum requests per window
- `MAX_VOTES_PER_DEVICE`: Maximum votes allowed per device
- `FRAUD_RISK_SCORE_CAPTCHA`: Risk score threshold for CAPTCHA
- `FRAUD_RISK_SCORE_SMS`: Risk score threshold for SMS verification

## Development Notes

- **CAPTCHA/SMS**: Currently using mock implementations for development. In production, integrate with real providers (Google reCAPTCHA, Twilio, etc.)
- **CORS**: Configured for local development. Adjust CORS settings for production
- **Database**: SQLite is used for simplicity. For production, consider PostgreSQL or MySQL

## Security Features

- Device fingerprinting using SHA-256 hashing
- IP-based rate limiting
- Fraud detection heuristics
- CAPTCHA/SMS verification for high-risk votes
- Input validation and sanitization
- SQL injection prevention (parameterized queries)

## License

MIT

```


Fixing a few issues and adding missing files:


```css
.voting-interface {
  background: white;
  border-radius: 12px;
  padding: 40px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.voting-header {
  text-align: center;
  margin-bottom: 30px;
}

.voting-header h1 {
  font-size: 28px;
  color: #333;
  font-weight: 600;
}

.voting-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.message {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border-radius: 8px;
  font-size: 14px;
  position: relative;
}

.message.success {
  background-color: #d4edda;
  color: #155724;
  border: 1px solid #c3e6cb;
}

.message.error {
  background-color: #f8d7da;
  color: #721c24;
  border: 1px solid #f5c6cb;
}

.message-icon {
  font-size: 18px;
  font-weight: bold;
}

.message-text {
  flex: 1;
}

.message-dismiss {
  background: none;
  border: none;
  font-size: 24px;
  line-height: 1;
  cursor: pointer;
  color: inherit;
  opacity: 0.6;
  padding: 0;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.message-dismiss:hover {
  opacity: 1;
}

.spinner {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-group label {
  font-size: 16px;
  font-weight: 500;
  color: #333;
}

.form-group input {
  padding: 12px 16px;
  font-size: 16px;
  border: 2px solid #ddd;
  border-radius: 8px;
  transition: border-color 0.2s;
}

.form-group input:focus {
  outline: none;
  border-color: #667eea;
}

.form-group input:disabled {
  background-color: #f5f5f5;
  cursor: not-allowed;
}

.submit-button {
  padding: 14px 24px;
  font-size: 16px;
  font-weight: 600;
  color: white;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.submit-button:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.submit-button:active:not(:disabled) {
  transform: translateY(0);
}

.submit-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.spinner {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}


```

```javascript
import axios from 'axios'
import CryptoJS from 'crypto-js'

// Note: crypto-js is a browser-compatible crypto library
// For production, you might want to use Web Crypto API instead

const API_BASE_URL = '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
})

/**
 * Generate device fingerprint hash
 */
export function generateDeviceFingerprint() {
  const userAgent = navigator.userAgent
  const screenResolution = `${window.screen.width}x${window.screen.height}`
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone
  const language = navigator.language
  const platform = navigator.platform

  // Create fingerprint string
  const fingerprintString = `${userAgent}|${screenResolution}|${timezone}|${language}|${platform}`

  // Hash using SHA-256
  const fingerprintHash = CryptoJS.SHA256(fingerprintString).toString()

  return fingerprintHash
}

/**
 * Submit a vote
 */
export async function submitVote(voteData) {
  try {
    const response = await api.post('/vote', voteData)
    return response.data
  } catch (error) {
    throw error
  }
}

/**
 * Get list of candidates
 */
export async function getCandidates() {
  try {
    const response = await api.get('/candidates')
    return response.data
  } catch (error) {
    throw error
  }
}

export default api


```

```ignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
ENV/
.venv
*.egg-info/
dist/
build/

# Database
*.db
*.sqlite
*.sqlite3

# Node
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
.pnpm-debug.log*

# Frontend build
frontend/dist/
frontend/build/

# Environment variables
.env
.env.local
.env.*.local

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Logs
*.log
logs/

```


Checking the backend code for issues:



Fixing duplicate CSS and moving the uuid import to the top:


```css
.voting-interface {
  background: white;
  border-radius: 12px;
  padding: 40px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.voting-header {
  text-align: center;
  margin-bottom: 30px;
}

.voting-header h1 {
  font-size: 28px;
  color: #333;
  font-weight: 600;
}

.voting-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.message {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border-radius: 8px;
  font-size: 14px;
  position: relative;
}

.message.success {
  background-color: #d4edda;
  color: #155724;
  border: 1px solid #c3e6cb;
}

.message.error {
  background-color: #f8d7da;
  color: #721c24;
  border: 1px solid #f5c6cb;
}

.message-icon {
  font-size: 18px;
  font-weight: bold;
}

.message-text {
  flex: 1;
}

.message-dismiss {
  background: none;
  border: none;
  font-size: 24px;
  line-height: 1;
  cursor: pointer;
  color: inherit;
  opacity: 0.6;
  padding: 0;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.message-dismiss:hover {
  opacity: 1;
}

.spinner {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-group label {
  font-size: 16px;
  font-weight: 500;
  color: #333;
}

.form-group input {
  padding: 12px 16px;
  font-size: 16px;
  border: 2px solid #ddd;
  border-radius: 8px;
  transition: border-color 0.2s;
}

.form-group input:focus {
  outline: none;
  border-color: #667eea;
}

.form-group input:disabled {
  background-color: #f5f5f5;
  cursor: not-allowed;
}

.submit-button {
  padding: 14px 24px;
  font-size: 16px;
  font-weight: 600;
  color: white;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.submit-button:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.submit-button:active:not(:disabled) {
  transform: translateY(0);
}

.submit-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}


```

```python
"""
Vote API endpoints
"""
import uuid
from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.database import get_db, Vote, DeviceToken
from app.utils.candidate import normalize_candidate_name, validate_candidate
from app.utils.device import generate_device_fingerprint, get_or_create_device_token
from app.utils.vote import validate_vote
from app.utils.fraud import detect_fraud
from app.utils.rate_limit import check_rate_limit
from app.utils.verification import verify_captcha, verify_sms_code

router = APIRouter()

class VoteRequest(BaseModel):
    candidateLastName: str
    deviceToken: Optional[str] = None
    deviceFingerprint: str
    user_agent: Optional[str] = None
    screen_resolution: Optional[str] = None
    timezone: Optional[str] = None
    language: Optional[str] = None
    platform: Optional[str] = None
    verificationToken: Optional[str] = None
    verificationType: Optional[str] = None
    smsCode: Optional[str] = None
    phoneNumber: Optional[str] = None

class VoteResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    deviceToken: Optional[str] = None
    votesRemaining: Optional[int] = None
    error: Optional[str] = None
    code: Optional[str] = None
    requiresVerification: Optional[bool] = None
    verificationType: Optional[str] = None
    riskScore: Optional[int] = None

def get_client_ip(request: Request) -> str:
    """Extract client IP address from request"""
    # Check for forwarded IP (when behind proxy)
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

@router.post("/vote", response_model=VoteResponse)
async def submit_vote(
    vote_request: VoteRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Submit a vote for a contestant
    """
    try:
        # Step 1: Rate limiting check
        ip_address = get_client_ip(request)
        rate_limit_check = check_rate_limit(db, ip_address, "/api/vote")
        if not rate_limit_check.get("allowed"):
            raise HTTPException(
                status_code=429,
                detail={
                    "success": False,
                    "error": "Too many requests. Please try again later.",
                    "code": "RATE_LIMIT_EXCEEDED",
                    "retryAfter": rate_limit_check.get("retry_after", 60)
                }
            )
        
        # Step 2: Validate request body
        if not vote_request.candidateLastName or not vote_request.candidateLastName.strip():
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "Invalid input: candidate last name is required",
                    "code": "INVALID_INPUT"
                }
            )
        
        # Step 3: Normalize candidate name
        normalized_name = normalize_candidate_name(vote_request.candidateLastName)
        
        # Step 4: Validate candidate exists
        candidate = validate_candidate(db, normalized_name)
        if not candidate:
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "Invalid candidate name",
                    "code": "INVALID_CANDIDATE"
                }
            )
        
        # Step 5: Generate/verify device fingerprint
        device_fingerprint_data = {
            "user_agent": vote_request.user_agent or request.headers.get("User-Agent", ""),
            "screen_resolution": vote_request.screen_resolution or "",
            "timezone": vote_request.timezone or "",
            "language": vote_request.language or request.headers.get("Accept-Language", ""),
            "platform": vote_request.platform or ""
        }
        device_fingerprint = generate_device_fingerprint(device_fingerprint_data)
        
        # Use provided fingerprint if available, otherwise use generated one
        fingerprint_to_use = vote_request.deviceFingerprint or device_fingerprint
        
        # Step 6: Get or create device token
        device_token_result = get_or_create_device_token(
            db,
            fingerprint_to_use,
            ip_address
        )
        
        if device_token_result.get("error"):
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": device_token_result["error"],
                    "code": "DEVICE_BLOCKED"
                }
            )
        
        device_token = device_token_result["token"]
        
        # If device token provided in request, verify it matches
        if vote_request.deviceToken and vote_request.deviceToken != device_token:
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": "Device token mismatch",
                    "code": "TOKEN_MISMATCH"
                }
            )
        
        # Step 7: Fraud detection
        user_agent = vote_request.user_agent or request.headers.get("User-Agent", "")
        fraud_check = detect_fraud(
            db,
            device_token,
            ip_address,
            user_agent,
            candidate.id
        )
        
        # Step 8: Verify CAPTCHA/SMS if provided
        if vote_request.verificationToken:
            if fraud_check.get("verification_type") == "CAPTCHA":
                if not verify_captcha(vote_request.verificationToken):
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "success": False,
                            "error": "CAPTCHA verification failed",
                            "code": "VERIFICATION_FAILED"
                        }
                    )
            elif fraud_check.get("verification_type") == "SMS":
                if not vote_request.smsCode or not vote_request.phoneNumber:
                    raise HTTPException(
                        status_code=400,
                        detail={
                            "success": False,
                            "error": "SMS code and phone number required",
                            "code": "MISSING_VERIFICATION"
                        }
                    )
                sms_verification = verify_sms_code(
                    db,
                    device_token,
                    vote_request.phoneNumber,
                    vote_request.smsCode,
                    candidate.last_name
                )
                if not sms_verification.get("valid"):
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "success": False,
                            "error": sms_verification.get("error", "SMS verification failed"),
                            "code": "VERIFICATION_FAILED"
                        }
                    )
        elif fraud_check.get("is_high_risk") and fraud_check.get("requires_verification"):
            # Return 403 with verification requirement
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": "Additional verification required",
                    "code": "VERIFICATION_REQUIRED",
                    "requiresVerification": True,
                    "verificationType": fraud_check.get("verification_type"),
                    "riskScore": fraud_check.get("risk_score")
                }
            )
        
        # Step 9: Validate vote constraints
        vote_validation = validate_vote(db, device_token, candidate.id)
        if not vote_validation.get("valid"):
            if vote_validation.get("requires_verification"):
                raise HTTPException(
                    status_code=403,
                    detail={
                        "success": False,
                        "error": vote_validation.get("error"),
                        "code": vote_validation.get("code"),
                        "requiresVerification": True,
                        "verificationType": "CAPTCHA"
                    }
                )
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": vote_validation.get("error"),
                    "code": vote_validation.get("code")
                }
            )
        
        # Step 10: Record vote
        import uuid
        vote_id = str(uuid.uuid4())
        vote = Vote(
            id=vote_id,
            device_token=device_token,
            device_fingerprint_hash=fingerprint_to_use,
            candidate_id=candidate.id,
            ip_address=ip_address,
            user_agent=user_agent,
            is_verified=fraud_check.get("requires_verification", False),
            verification_type=fraud_check.get("verification_type")
        )
        db.add(vote)
        
        # Step 11: Update device token vote count
        device_token_obj = db.query(DeviceToken).filter(DeviceToken.token == device_token).first()
        if device_token_obj:
            device_token_obj.total_votes += 1
            device_token_obj.last_seen = datetime.utcnow()
        
        db.commit()
        
        # Step 12: Return success
        return VoteResponse(
            success=True,
            message="Vote recorded successfully",
            deviceToken=device_token,
            votesRemaining=vote_validation.get("votes_remaining")
        )
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": "Internal server error",
                "code": "SERVER_ERROR"
            }
        )


```

```python
"""
Vote API endpoints
"""
import uuid
from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.database import get_db, Vote, DeviceToken
from app.utils.candidate import normalize_candidate_name, validate_candidate
from app.utils.device import generate_device_fingerprint, get_or_create_device_token
from app.utils.vote import validate_vote
from app.utils.fraud import detect_fraud
from app.utils.rate_limit import check_rate_limit
from app.utils.verification import verify_captcha, verify_sms_code

router = APIRouter()

class VoteRequest(BaseModel):
    candidateLastName: str
    deviceToken: Optional[str] = None
    deviceFingerprint: str
    user_agent: Optional[str] = None
    screen_resolution: Optional[str] = None
    timezone: Optional[str] = None
    language: Optional[str] = None
    platform: Optional[str] = None
    verificationToken: Optional[str] = None
    verificationType: Optional[str] = None
    smsCode: Optional[str] = None
    phoneNumber: Optional[str] = None

class VoteResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    deviceToken: Optional[str] = None
    votesRemaining: Optional[int] = None
    error: Optional[str] = None
    code: Optional[str] = None
    requiresVerification: Optional[bool] = None
    verificationType: Optional[str] = None
    riskScore: Optional[int] = None

def get_client_ip(request: Request) -> str:
    """Extract client IP address from request"""
    # Check for forwarded IP (when behind proxy)
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

@router.post("/vote", response_model=VoteResponse)
async def submit_vote(
    vote_request: VoteRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Submit a vote for a contestant
    """
    try:
        # Step 1: Rate limiting check
        ip_address = get_client_ip(request)
        rate_limit_check = check_rate_limit(db, ip_address, "/api/vote")
        if not rate_limit_check.get("allowed"):
            raise HTTPException(
                status_code=429,
                detail={
                    "success": False,
                    "error": "Too many requests. Please try again later.",
                    "code": "RATE_LIMIT_EXCEEDED",
                    "retryAfter": rate_limit_check.get("retry_after", 60)
                }
            )
        
        # Step 2: Validate request body
        if not vote_request.candidateLastName or not vote_request.candidateLastName.strip():
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "Invalid input: candidate last name is required",
                    "code": "INVALID_INPUT"
                }
            )
        
        # Step 3: Normalize candidate name
        normalized_name = normalize_candidate_name(vote_request.candidateLastName)
        
        # Step 4: Validate candidate exists
        candidate = validate_candidate(db, normalized_name)
        if not candidate:
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "Invalid candidate name",
                    "code": "INVALID_CANDIDATE"
                }
            )
        
        # Step 5: Generate/verify device fingerprint
        device_fingerprint_data = {
            "user_agent": vote_request.user_agent or request.headers.get("User-Agent", ""),
            "screen_resolution": vote_request.screen_resolution or "",
            "timezone": vote_request.timezone or "",
            "language": vote_request.language or request.headers.get("Accept-Language", ""),
            "platform": vote_request.platform or ""
        }
        device_fingerprint = generate_device_fingerprint(device_fingerprint_data)
        
        # Use provided fingerprint if available, otherwise use generated one
        fingerprint_to_use = vote_request.deviceFingerprint or device_fingerprint
        
        # Step 6: Get or create device token
        device_token_result = get_or_create_device_token(
            db,
            fingerprint_to_use,
            ip_address
        )
        
        if device_token_result.get("error"):
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": device_token_result["error"],
                    "code": "DEVICE_BLOCKED"
                }
            )
        
        device_token = device_token_result["token"]
        
        # If device token provided in request, verify it matches
        if vote_request.deviceToken and vote_request.deviceToken != device_token:
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": "Device token mismatch",
                    "code": "TOKEN_MISMATCH"
                }
            )
        
        # Step 7: Fraud detection
        user_agent = vote_request.user_agent or request.headers.get("User-Agent", "")
        fraud_check = detect_fraud(
            db,
            device_token,
            ip_address,
            user_agent,
            candidate.id
        )
        
        # Step 8: Verify CAPTCHA/SMS if provided
        if vote_request.verificationToken:
            if fraud_check.get("verification_type") == "CAPTCHA":
                if not verify_captcha(vote_request.verificationToken):
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "success": False,
                            "error": "CAPTCHA verification failed",
                            "code": "VERIFICATION_FAILED"
                        }
                    )
            elif fraud_check.get("verification_type") == "SMS":
                if not vote_request.smsCode or not vote_request.phoneNumber:
                    raise HTTPException(
                        status_code=400,
                        detail={
                            "success": False,
                            "error": "SMS code and phone number required",
                            "code": "MISSING_VERIFICATION"
                        }
                    )
                sms_verification = verify_sms_code(
                    db,
                    device_token,
                    vote_request.phoneNumber,
                    vote_request.smsCode,
                    candidate.last_name
                )
                if not sms_verification.get("valid"):
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "success": False,
                            "error": sms_verification.get("error", "SMS verification failed"),
                            "code": "VERIFICATION_FAILED"
                        }
                    )
        elif fraud_check.get("is_high_risk") and fraud_check.get("requires_verification"):
            # Return 403 with verification requirement
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": "Additional verification required",
                    "code": "VERIFICATION_REQUIRED",
                    "requiresVerification": True,
                    "verificationType": fraud_check.get("verification_type"),
                    "riskScore": fraud_check.get("risk_score")
                }
            )
        
        # Step 9: Validate vote constraints
        vote_validation = validate_vote(db, device_token, candidate.id)
        if not vote_validation.get("valid"):
            if vote_validation.get("requires_verification"):
                raise HTTPException(
                    status_code=403,
                    detail={
                        "success": False,
                        "error": vote_validation.get("error"),
                        "code": vote_validation.get("code"),
                        "requiresVerification": True,
                        "verificationType": "CAPTCHA"
                    }
                )
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": vote_validation.get("error"),
                    "code": vote_validation.get("code")
                }
            )
        
        # Step 10: Record vote
        vote_id = str(uuid.uuid4())
        vote = Vote(
            id=vote_id,
            device_token=device_token,
            device_fingerprint_hash=fingerprint_to_use,
            candidate_id=candidate.id,
            ip_address=ip_address,
            user_agent=user_agent,
            is_verified=fraud_check.get("requires_verification", False),
            verification_type=fraud_check.get("verification_type")
        )
        db.add(vote)
        
        # Step 11: Update device token vote count
        device_token_obj = db.query(DeviceToken).filter(DeviceToken.token == device_token).first()
        if device_token_obj:
            device_token_obj.total_votes += 1
            device_token_obj.last_seen = datetime.utcnow()
        
        db.commit()
        
        # Step 12: Return success
        return VoteResponse(
            success=True,
            message="Vote recorded successfully",
            deviceToken=device_token,
            votesRemaining=vote_validation.get("votes_remaining")
        )
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": "Internal server error",
                "code": "SERVER_ERROR"
            }
        )


```


Fixing the SQLite database URL format:


```python
"""
Application configuration
"""
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # Database (SQLite format: sqlite:///path/to/database.db)
    DATABASE_URL: str = "sqlite:///./voting.db"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Rate limiting
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    RATE_LIMIT_MAX_REQUESTS: int = 10
    
    # Vote limits
    MAX_VOTES_PER_DEVICE: int = 3
    
    # Fraud detection thresholds
    FRAUD_RISK_SCORE_CAPTCHA: int = 40
    FRAUD_RISK_SCORE_SMS: int = 70
    
    # Verification
    SMS_CODE_EXPIRY_MINUTES: int = 10
    SMS_CODE_MAX_ATTEMPTS: int = 3
    
    # CAPTCHA (mock for development)
    CAPTCHA_SECRET_KEY: str = "mock-secret-key"
    CAPTCHA_SITE_KEY: str = "mock-site-key"
    
    # SMS Provider (mock for development)
    SMS_PROVIDER_API_KEY: str = "mock-sms-api-key"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()


```

```markdown
# Backend - FastAPI Voting System

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Database

The SQLite database (`voting.db`) will be created automatically on first run. The database is seeded with sample candidates.

## Environment Variables

Create a `.env` file in the backend directory to override default settings:

```
DATABASE_URL=sqlite:///./voting.db
RATE_LIMIT_WINDOW_SECONDS=60
RATE_LIMIT_MAX_REQUESTS=10
MAX_VOTES_PER_DEVICE=3
FRAUD_RISK_SCORE_CAPTCHA=40
FRAUD_RISK_SCORE_SMS=70
```

```

```markdown
# Frontend - React Voting Interface

## Setup

1. Install dependencies:
```bash
npm install
```

2. Start development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

## Build

To create a production build:
```bash
npm run build
```

The built files will be in the `dist/` directory.

## Features

- Simple voting interface with text input
- Device fingerprinting for vote tracking
- Success/error message display
- Auto-focus on input field
- Loading states during submission

```


Checking for issues and verifying everything is set up correctly:



Creating a quick start script and verifying the setup:


```bat
@echo off
echo Starting FastAPI Backend...
cd backend
python main.py

```

```bat
@echo off
echo Starting React Frontend...
cd frontend
npm install
npm run dev

```


Verifying the SQLite database URL format:


```python
"""
Application configuration
"""
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # Database (SQLite format: sqlite:///path/to/database.db)
    # Use sqlite:///voting.db for relative path in current directory
    DATABASE_URL: str = "sqlite:///voting.db"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Rate limiting
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    RATE_LIMIT_MAX_REQUESTS: int = 10
    
    # Vote limits
    MAX_VOTES_PER_DEVICE: int = 3
    
    # Fraud detection thresholds
    FRAUD_RISK_SCORE_CAPTCHA: int = 40
    FRAUD_RISK_SCORE_SMS: int = 70
    
    # Verification
    SMS_CODE_EXPIRY_MINUTES: int = 10
    SMS_CODE_MAX_ATTEMPTS: int = 3
    
    # CAPTCHA (mock for development)
    CAPTCHA_SECRET_KEY: str = "mock-secret-key"
    CAPTCHA_SITE_KEY: str = "mock-site-key"
    
    # SMS Provider (mock for development)
    SMS_PROVIDER_API_KEY: str = "mock-sms-api-key"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()


```


## Implementation summary

### Backend (FastAPI + SQLite)
- FastAPI application with SQLite database
- Database models: votes, device_tokens, candidates, rate_limit_log, sms_verifications
- API endpoints:
  - `POST /api/vote` — Submit vote
  - `GET /api/candidates` — Get candidates list
  - `POST /api/verify-captcha` — Verify CAPTCHA
  - `POST /api/verify-sms` — Request SMS verification
  - `POST /api/verify-sms-code` — Verify SMS code
- Core logic:
  - Candidate name normalization
  - Device fingerprinting (SHA-256)
  - Vote validation (duplicate check, max votes per device)
  - Fraud detection (risk scoring)
  - Rate limiting (sliding window)
  - CAPTCHA/SMS verification (mock implementations)

### Frontend (React + Vite)
- React voting interface
- Device fingerprinting and token management
- Success/error message display
- Loading states and form validation
- Auto-focus and auto-dismiss messages

### Project structure
```
.
├── backend/          # FastAPI backend
│   ├── app/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── routes/   # API endpoints
│   │   └── utils/    # Core logic utilities
│   ├── main.py
│   └── requirements.txt
├── frontend/         # React frontend
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   └── App.jsx
│   └── package.json
├── README.md
└── DESIGN.md
```

### To run

Backend:
```bash
cd backend
pip install -r requirements.txt
python main.py
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

The backend runs on `http://localhost:8000` and the frontend on `http://localhost:3000`.

### Features implemented
- Secure voting with device fingerprinting
- Fraud detection with risk scoring
- Rate limiting (IP-based)
- Vote constraints (one per candidate, max 3 per device)
- CAPTCHA/SMS verification flows (mock)
- Simple, clean UI

The system follows the design document and is ready for development and testing. For production, integrate real CAPTCHA (Google reCAPTCHA) and SMS (Twilio) providers.

```plaintext
.
├── backend/          # FastAPI backend
│   ├── app/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── routes/   # API endpoints
│   │   └── utils/    # Core logic utilities
│   ├── main.py
│   └── requirements.txt
├── frontend/         # React frontend
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   └── App.jsx
│   └── package.json
├── README.md
└── DESIGN.md
```

```shellscript
cd backend
pip install -r requirements.txt
python main.py
```

```shellscript
cd frontend
npm install
npm run dev
```

---

**User**

remove unnecessary comments from the code 

---

**Cursor**


Removing unnecessary comments across the codebase. Checking files for comments to remove:



Removing unnecessary comments while keeping docstrings and important context:


```python
"""
Application configuration
"""
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///voting.db"
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    RATE_LIMIT_MAX_REQUESTS: int = 10
    MAX_VOTES_PER_DEVICE: int = 3
    FRAUD_RISK_SCORE_CAPTCHA: int = 40
    FRAUD_RISK_SCORE_SMS: int = 70
    SMS_CODE_EXPIRY_MINUTES: int = 10
    SMS_CODE_MAX_ATTEMPTS: int = 3
    CAPTCHA_SECRET_KEY: str = "mock-secret-key"
    CAPTCHA_SITE_KEY: str = "mock-site-key"
    SMS_PROVIDER_API_KEY: str = "mock-sms-api-key"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()


```

```python
"""
Database setup and models
"""
from sqlalchemy import create_engine, Column, String, Integer, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import func
from datetime import datetime
import uuid

from app.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
class Vote(Base):
    __tablename__ = "votes"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    device_token = Column(String, nullable=False, index=True)
    device_fingerprint_hash = Column(String(64), nullable=False, index=True)
    candidate_id = Column(Integer, nullable=False, index=True)
    ip_address = Column(String(45), nullable=False, index=True)
    user_agent = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    is_verified = Column(Boolean, default=False)
    verification_type = Column(String(20))

class DeviceToken(Base):
    __tablename__ = "device_tokens"
    
    token = Column(String, primary_key=True)
    device_fingerprint_hash = Column(String(64), nullable=False, unique=True, index=True)
    ip_address = Column(String(45))
    first_seen = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_seen = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    total_votes = Column(Integer, default=0)
    is_blocked = Column(Boolean, default=False)
    block_reason = Column(String(255))

class Candidate(Base):
    __tablename__ = "candidates"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    normalized_last_name = Column(String(100), nullable=False, unique=True, index=True)
    is_active = Column(Boolean, default=True)

class RateLimitLog(Base):
    __tablename__ = "rate_limit_log"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ip_address = Column(String(45), nullable=False, index=True)
    endpoint = Column(String(100), nullable=False)
    request_count = Column(Integer, default=1)
    window_start = Column(DateTime, nullable=False, index=True)
    window_end = Column(DateTime, nullable=False)

class SMSVerification(Base):
    __tablename__ = "sms_verifications"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    device_token = Column(String, nullable=False, index=True)
    phone_number = Column(String(20), nullable=False)
    verification_code = Column(String(6), nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    is_verified = Column(Boolean, default=False)
    attempts = Column(Integer, default=0)
    candidate_last_name = Column(String(100))

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    
    # Seed candidates if table is empty
    db = SessionLocal()
    try:
        if db.query(Candidate).count() == 0:
            # Seed some sample candidates
            candidates = [
                Candidate(first_name="John", last_name="Smith", normalized_last_name="smith"),
                Candidate(first_name="Jane", last_name="Doe", normalized_last_name="doe"),
                Candidate(first_name="Michael", last_name="Johnson", normalized_last_name="johnson"),
                Candidate(first_name="Sarah", last_name="Williams", normalized_last_name="williams"),
            ]
            for candidate in candidates:
                db.add(candidate)
            db.commit()
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

def get_db():
    """Dependency for database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


```

```python
"""
Database setup and models
"""
from sqlalchemy import create_engine, Column, String, Integer, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import func
from datetime import datetime
import uuid

from app.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
class Vote(Base):
    __tablename__ = "votes"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    device_token = Column(String, nullable=False, index=True)
    device_fingerprint_hash = Column(String(64), nullable=False, index=True)
    candidate_id = Column(Integer, nullable=False, index=True)
    ip_address = Column(String(45), nullable=False, index=True)
    user_agent = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    is_verified = Column(Boolean, default=False)
    verification_type = Column(String(20))

class DeviceToken(Base):
    __tablename__ = "device_tokens"
    
    token = Column(String, primary_key=True)
    device_fingerprint_hash = Column(String(64), nullable=False, unique=True, index=True)
    ip_address = Column(String(45))
    first_seen = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_seen = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    total_votes = Column(Integer, default=0)
    is_blocked = Column(Boolean, default=False)
    block_reason = Column(String(255))

class Candidate(Base):
    __tablename__ = "candidates"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    normalized_last_name = Column(String(100), nullable=False, unique=True, index=True)
    is_active = Column(Boolean, default=True)

class RateLimitLog(Base):
    __tablename__ = "rate_limit_log"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    ip_address = Column(String(45), nullable=False, index=True)
    endpoint = Column(String(100), nullable=False)
    request_count = Column(Integer, default=1)
    window_start = Column(DateTime, nullable=False, index=True)
    window_end = Column(DateTime, nullable=False)

class SMSVerification(Base):
    __tablename__ = "sms_verifications"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    device_token = Column(String, nullable=False, index=True)
    phone_number = Column(String(20), nullable=False)
    verification_code = Column(String(6), nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    is_verified = Column(Boolean, default=False)
    attempts = Column(Integer, default=0)
    candidate_last_name = Column(String(100))

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        if db.query(Candidate).count() == 0:
            candidates = [
                Candidate(first_name="John", last_name="Smith", normalized_last_name="smith"),
                Candidate(first_name="Jane", last_name="Doe", normalized_last_name="doe"),
                Candidate(first_name="Michael", last_name="Johnson", normalized_last_name="johnson"),
                Candidate(first_name="Sarah", last_name="Williams", normalized_last_name="williams"),
            ]
            for candidate in candidates:
                db.add(candidate)
            db.commit()
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

def get_db():
    """Dependency for database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


```

```python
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


```

```python
"""
Device fingerprinting and token management
"""
import hashlib
import uuid
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.database import DeviceToken
from datetime import datetime

def generate_device_fingerprint(request_data: Dict[str, Any]) -> str:
    """
    Generate device fingerprint hash from request data
    Components: user_agent, screen_resolution, timezone, language, platform
    """
    user_agent = request_data.get("user_agent", "")
    screen_resolution = request_data.get("screen_resolution", "")
    timezone = request_data.get("timezone", "")
    language = request_data.get("language", "")
    platform = request_data.get("platform", "")
    
    fingerprint_string = f"{user_agent}|{screen_resolution}|{timezone}|{language}|{platform}"
    fingerprint_hash = hashlib.sha256(fingerprint_string.encode()).hexdigest()
    
    return fingerprint_hash

def get_or_create_device_token(
    db: Session,
    device_fingerprint_hash: str,
    ip_address: str
) -> Dict[str, Any]:
    """
    Get existing device token or create new one
    Returns dict with 'token' and 'is_new' keys
    """
    # Check if token exists for this fingerprint
    existing_token = db.query(DeviceToken).filter(
        DeviceToken.device_fingerprint_hash == device_fingerprint_hash
    ).first()
    
    if existing_token:
        # Update last_seen timestamp
        existing_token.last_seen = datetime.utcnow()
        db.commit()
        
        if existing_token.is_blocked:
            return {
                "error": "Device is blocked",
                "token": None,
                "is_new": False
            }
        
        return {
            "token": existing_token.token,
            "is_new": False
        }
    
    # Create new token
    new_token = str(uuid.uuid4())
    
    device_token = DeviceToken(
        token=new_token,
        device_fingerprint_hash=device_fingerprint_hash,
        ip_address=ip_address,
        first_seen=datetime.utcnow(),
        last_seen=datetime.utcnow()
    )
    
    db.add(device_token)
    db.commit()
    
    return {
        "token": new_token,
        "is_new": True
    }

def get_device_token(db: Session, token: str) -> Optional[DeviceToken]:
    """Get device token by token string"""
    return db.query(DeviceToken).filter(DeviceToken.token == token).first()


```

```python
"""
Device fingerprinting and token management
"""
import hashlib
import uuid
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.database import DeviceToken
from datetime import datetime

def generate_device_fingerprint(request_data: Dict[str, Any]) -> str:
    """
    Generate device fingerprint hash from request data
    Components: user_agent, screen_resolution, timezone, language, platform
    """
    user_agent = request_data.get("user_agent", "")
    screen_resolution = request_data.get("screen_resolution", "")
    timezone = request_data.get("timezone", "")
    language = request_data.get("language", "")
    platform = request_data.get("platform", "")
    
    fingerprint_string = f"{user_agent}|{screen_resolution}|{timezone}|{language}|{platform}"
    fingerprint_hash = hashlib.sha256(fingerprint_string.encode()).hexdigest()
    
    return fingerprint_hash

def get_or_create_device_token(
    db: Session,
    device_fingerprint_hash: str,
    ip_address: str
) -> Dict[str, Any]:
    """
    Get existing device token or create new one
    Returns dict with 'token' and 'is_new' keys
    """
    existing_token = db.query(DeviceToken).filter(
        DeviceToken.device_fingerprint_hash == device_fingerprint_hash
    ).first()
    
    if existing_token:
        existing_token.last_seen = datetime.utcnow()
        db.commit()
        
        if existing_token.is_blocked:
            return {
                "error": "Device is blocked",
                "token": None,
                "is_new": False
            }
        
        return {
            "token": existing_token.token,
            "is_new": False
        }
    
    new_token = str(uuid.uuid4())
    
    device_token = DeviceToken(
        token=new_token,
        device_fingerprint_hash=device_fingerprint_hash,
        ip_address=ip_address,
        first_seen=datetime.utcnow(),
        last_seen=datetime.utcnow()
    )
    
    db.add(device_token)
    db.commit()
    
    return {
        "token": new_token,
        "is_new": True
    }

def get_device_token(db: Session, token: str) -> Optional[DeviceToken]:
    """Get device token by token string"""
    return db.query(DeviceToken).filter(DeviceToken.token == token).first()


```

```python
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


```

```python
"""
Fraud detection heuristics
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func, distinct
from datetime import datetime, timedelta
from app.database import Vote, RateLimitLog
from app.config import settings

def detect_fraud(
    db: Session,
    device_token: str,
    ip_address: str,
    user_agent: str,
    candidate_id: int
) -> Dict[str, Any]:
    """
    Detect potential fraud based on heuristics
    Returns dict with risk score, factors, and verification requirements
    """
    risk_score = 0
    risk_factors: List[str] = []
    
    five_minutes_ago = datetime.utcnow() - timedelta(minutes=5)
    recent_votes = db.query(func.count(Vote.id)).filter(
        Vote.device_token == device_token,
        Vote.created_at > five_minutes_ago
    ).scalar() or 0
    
    if recent_votes >= 2:
        risk_score += 30
        risk_factors.append("Multiple rapid votes")
    
    one_hour_ago = datetime.utcnow() - timedelta(hours=1)
    ip_history_count = db.query(func.count(distinct(Vote.ip_address))).filter(
        Vote.device_token == device_token,
        Vote.created_at > one_hour_ago
    ).scalar() or 0
    
    if ip_history_count > 1:
        risk_score += 40
        risk_factors.append("IP address changed")
    
    one_minute_ago = datetime.utcnow() - timedelta(minutes=1)
    ip_requests = db.query(func.sum(RateLimitLog.request_count)).filter(
        RateLimitLog.ip_address == ip_address,
        RateLimitLog.window_start > one_minute_ago
    ).scalar() or 0
    
    if ip_requests > 20:
        risk_score += 25
        risk_factors.append("High IP request rate")
    
    suspicious_patterns = ["bot", "crawler", "spider", "scraper"]
    if any(pattern in user_agent.lower() for pattern in suspicious_patterns):
        risk_score += 15
        risk_factors.append("Suspicious user agent")
    
    device_tokens_from_ip = db.query(func.count(distinct(Vote.device_token))).filter(
        Vote.ip_address == ip_address,
        Vote.created_at > one_hour_ago
    ).scalar() or 0
    
    if device_tokens_from_ip > 5:
        risk_score += 35
        risk_factors.append("Multiple devices from same IP")
    
    if risk_score >= settings.FRAUD_RISK_SCORE_SMS:
        return {
            "is_high_risk": True,
            "requires_verification": True,
            "verification_type": "SMS",
            "risk_score": risk_score,
            "risk_factors": risk_factors
        }
    elif risk_score >= settings.FRAUD_RISK_SCORE_CAPTCHA:
        return {
            "is_high_risk": True,
            "requires_verification": True,
            "verification_type": "CAPTCHA",
            "risk_score": risk_score,
            "risk_factors": risk_factors
        }
    
    return {
        "is_high_risk": False,
        "requires_verification": False,
        "risk_score": risk_score,
        "risk_factors": risk_factors
    }


```

```python
"""
Rate limiting utilities
"""
from typing import Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from app.database import RateLimitLog
from app.config import settings

def check_rate_limit(db: Session, ip_address: str, endpoint: str) -> Dict[str, Any]:
    """
    Check if request exceeds rate limit
    Returns dict with 'allowed', 'retry_after' keys
    """
    current_time = datetime.utcnow()
    window_start = current_time - timedelta(seconds=settings.RATE_LIMIT_WINDOW_SECONDS)
    
    request_count = db.query(func.sum(RateLimitLog.request_count)).filter(
        RateLimitLog.ip_address == ip_address,
        RateLimitLog.endpoint == endpoint,
        RateLimitLog.window_start >= window_start
    ).scalar() or 0
    
    if request_count >= settings.RATE_LIMIT_MAX_REQUESTS:
        oldest_request = db.query(func.min(RateLimitLog.window_start)).filter(
            RateLimitLog.ip_address == ip_address,
            RateLimitLog.endpoint == endpoint
        ).scalar()
        
        if oldest_request:
            retry_after = int((oldest_request + timedelta(seconds=settings.RATE_LIMIT_WINDOW_SECONDS) - current_time).total_seconds())
            retry_after = max(0, retry_after)
        else:
            retry_after = settings.RATE_LIMIT_WINDOW_SECONDS
        
        return {
            "allowed": False,
            "retry_after": retry_after,
            "reason": "Rate limit exceeded"
        }
    
    window_end = window_start + timedelta(seconds=settings.RATE_LIMIT_WINDOW_SECONDS)
    rate_limit_log = RateLimitLog(
        ip_address=ip_address,
        endpoint=endpoint,
        request_count=1,
        window_start=window_start,
        window_end=window_end
    )
    db.add(rate_limit_log)
    db.commit()
    
    return {
        "allowed": True
    }


```

```python
"""
Verification utilities for CAPTCHA and SMS
"""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import random
import string
from app.database import SMSVerification
from app.config import settings

def verify_captcha(captcha_token: str) -> bool:
    """
    Verify CAPTCHA token (mock implementation for development)
    In production, this would verify with Google reCAPTCHA or hCaptcha
    """
    return bool(captcha_token and len(captcha_token) > 0)

def generate_sms_code() -> str:
    """Generate 6-digit SMS verification code"""
    return ''.join(random.choices(string.digits, k=6))

def create_sms_verification(
    db: Session,
    device_token: str,
    phone_number: str,
    candidate_last_name: str
) -> SMSVerification:
    """
    Create SMS verification record and send code
    Returns SMSVerification object
    """
    # Generate verification code
    verification_code = generate_sms_code()
    
    # Set expiry time
    expires_at = datetime.utcnow() + timedelta(minutes=settings.SMS_CODE_EXPIRY_MINUTES)
    
    # Create verification record
    sms_verification = SMSVerification(
        device_token=device_token,
        phone_number=phone_number,
        verification_code=verification_code,
        expires_at=expires_at,
        candidate_last_name=candidate_last_name
    )
    
    db.add(sms_verification)
    db.commit()
    
    # In production, send SMS via provider (Twilio, AWS SNS, etc.)
    # For now, we'll just log it (in development, you might want to return the code)
    print(f"[MOCK SMS] Code for {phone_number}: {verification_code}")
    
    return sms_verification

def verify_sms_code(
    db: Session,
    device_token: str,
    phone_number: str,
    sms_code: str,
    candidate_last_name: str
) -> Dict[str, Any]:
    """
    Verify SMS code
    Returns dict with 'valid' and 'error' keys
    """
    # Find active verification
    sms_verification = db.query(SMSVerification).filter(
        SMSVerification.device_token == device_token,
        SMSVerification.phone_number == phone_number,
        SMSVerification.candidate_last_name == candidate_last_name,
        SMSVerification.is_verified == False,
        SMSVerification.expires_at > datetime.utcnow()
    ).first()
    
    if not sms_verification:
        return {
            "valid": False,
            "error": "Invalid or expired verification code"
        }
    
    # Check attempts
    if sms_verification.attempts >= settings.SMS_CODE_MAX_ATTEMPTS:
        return {
            "valid": False,
            "error": "Maximum verification attempts exceeded"
        }
    
    # Increment attempts
    sms_verification.attempts += 1
    
    # Verify code
    if sms_verification.verification_code != sms_code:
        db.commit()
        return {
            "valid": False,
            "error": "Invalid verification code"
        }
    
    # Mark as verified
    sms_verification.is_verified = True
    db.commit()
    
    return {
        "valid": True
    }


```

```python
"""
Verification utilities for CAPTCHA and SMS
"""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import random
import string
from app.database import SMSVerification
from app.config import settings

def verify_captcha(captcha_token: str) -> bool:
    """
    Verify CAPTCHA token (mock implementation for development)
    In production, this would verify with Google reCAPTCHA or hCaptcha
    """
    return bool(captcha_token and len(captcha_token) > 0)

def generate_sms_code() -> str:
    """Generate 6-digit SMS verification code"""
    return ''.join(random.choices(string.digits, k=6))

def create_sms_verification(
    db: Session,
    device_token: str,
    phone_number: str,
    candidate_last_name: str
) -> SMSVerification:
    """
    Create SMS verification record and send code
    Returns SMSVerification object
    """
    verification_code = generate_sms_code()
    expires_at = datetime.utcnow() + timedelta(minutes=settings.SMS_CODE_EXPIRY_MINUTES)
    
    sms_verification = SMSVerification(
        device_token=device_token,
        phone_number=phone_number,
        verification_code=verification_code,
        expires_at=expires_at,
        candidate_last_name=candidate_last_name
    )
    
    db.add(sms_verification)
    db.commit()
    
    print(f"[MOCK SMS] Code for {phone_number}: {verification_code}")
    
    return sms_verification

def verify_sms_code(
    db: Session,
    device_token: str,
    phone_number: str,
    sms_code: str,
    candidate_last_name: str
) -> Dict[str, Any]:
    """
    Verify SMS code
    Returns dict with 'valid' and 'error' keys
    """
    # Find active verification
    sms_verification = db.query(SMSVerification).filter(
        SMSVerification.device_token == device_token,
        SMSVerification.phone_number == phone_number,
        SMSVerification.candidate_last_name == candidate_last_name,
        SMSVerification.is_verified == False,
        SMSVerification.expires_at > datetime.utcnow()
    ).first()
    
    if not sms_verification:
        return {
            "valid": False,
            "error": "Invalid or expired verification code"
        }
    
    # Check attempts
    if sms_verification.attempts >= settings.SMS_CODE_MAX_ATTEMPTS:
        return {
            "valid": False,
            "error": "Maximum verification attempts exceeded"
        }
    
    # Increment attempts
    sms_verification.attempts += 1
    
    # Verify code
    if sms_verification.verification_code != sms_code:
        db.commit()
        return {
            "valid": False,
            "error": "Invalid verification code"
        }
    
    # Mark as verified
    sms_verification.is_verified = True
    db.commit()
    
    return {
        "valid": True
    }


```

```python
"""
Verification utilities for CAPTCHA and SMS
"""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import random
import string
from app.database import SMSVerification
from app.config import settings

def verify_captcha(captcha_token: str) -> bool:
    """
    Verify CAPTCHA token (mock implementation for development)
    In production, this would verify with Google reCAPTCHA or hCaptcha
    """
    return bool(captcha_token and len(captcha_token) > 0)

def generate_sms_code() -> str:
    """Generate 6-digit SMS verification code"""
    return ''.join(random.choices(string.digits, k=6))

def create_sms_verification(
    db: Session,
    device_token: str,
    phone_number: str,
    candidate_last_name: str
) -> SMSVerification:
    """
    Create SMS verification record and send code
    Returns SMSVerification object
    """
    verification_code = generate_sms_code()
    expires_at = datetime.utcnow() + timedelta(minutes=settings.SMS_CODE_EXPIRY_MINUTES)
    
    sms_verification = SMSVerification(
        device_token=device_token,
        phone_number=phone_number,
        verification_code=verification_code,
        expires_at=expires_at,
        candidate_last_name=candidate_last_name
    )
    
    db.add(sms_verification)
    db.commit()
    
    print(f"[MOCK SMS] Code for {phone_number}: {verification_code}")
    
    return sms_verification

def verify_sms_code(
    db: Session,
    device_token: str,
    phone_number: str,
    sms_code: str,
    candidate_last_name: str
) -> Dict[str, Any]:
    """
    Verify SMS code
    Returns dict with 'valid' and 'error' keys
    """
    sms_verification = db.query(SMSVerification).filter(
        SMSVerification.device_token == device_token,
        SMSVerification.phone_number == phone_number,
        SMSVerification.candidate_last_name == candidate_last_name,
        SMSVerification.is_verified == False,
        SMSVerification.expires_at > datetime.utcnow()
    ).first()
    
    if not sms_verification:
        return {
            "valid": False,
            "error": "Invalid or expired verification code"
        }
    
    if sms_verification.attempts >= settings.SMS_CODE_MAX_ATTEMPTS:
        return {
            "valid": False,
            "error": "Maximum verification attempts exceeded"
        }
    
    sms_verification.attempts += 1
    
    if sms_verification.verification_code != sms_code:
        db.commit()
        return {
            "valid": False,
            "error": "Invalid verification code"
        }
    
    sms_verification.is_verified = True
    db.commit()
    
    return {
        "valid": True
    }


```

```python
"""
Vote API endpoints
"""
import uuid
from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.database import get_db, Vote, DeviceToken
from app.utils.candidate import normalize_candidate_name, validate_candidate
from app.utils.device import generate_device_fingerprint, get_or_create_device_token
from app.utils.vote import validate_vote
from app.utils.fraud import detect_fraud
from app.utils.rate_limit import check_rate_limit
from app.utils.verification import verify_captcha, verify_sms_code

router = APIRouter()

class VoteRequest(BaseModel):
    candidateLastName: str
    deviceToken: Optional[str] = None
    deviceFingerprint: str
    user_agent: Optional[str] = None
    screen_resolution: Optional[str] = None
    timezone: Optional[str] = None
    language: Optional[str] = None
    platform: Optional[str] = None
    verificationToken: Optional[str] = None
    verificationType: Optional[str] = None
    smsCode: Optional[str] = None
    phoneNumber: Optional[str] = None

class VoteResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    deviceToken: Optional[str] = None
    votesRemaining: Optional[int] = None
    error: Optional[str] = None
    code: Optional[str] = None
    requiresVerification: Optional[bool] = None
    verificationType: Optional[str] = None
    riskScore: Optional[int] = None

def get_client_ip(request: Request) -> str:
    """Extract client IP address from request"""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

@router.post("/vote", response_model=VoteResponse)
async def submit_vote(
    vote_request: VoteRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Submit a vote for a contestant
    """
    try:
        # Step 1: Rate limiting check
        ip_address = get_client_ip(request)
        rate_limit_check = check_rate_limit(db, ip_address, "/api/vote")
        if not rate_limit_check.get("allowed"):
            raise HTTPException(
                status_code=429,
                detail={
                    "success": False,
                    "error": "Too many requests. Please try again later.",
                    "code": "RATE_LIMIT_EXCEEDED",
                    "retryAfter": rate_limit_check.get("retry_after", 60)
                }
            )
        
        # Step 2: Validate request body
        if not vote_request.candidateLastName or not vote_request.candidateLastName.strip():
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "Invalid input: candidate last name is required",
                    "code": "INVALID_INPUT"
                }
            )
        
        # Step 3: Normalize candidate name
        normalized_name = normalize_candidate_name(vote_request.candidateLastName)
        
        # Step 4: Validate candidate exists
        candidate = validate_candidate(db, normalized_name)
        if not candidate:
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "Invalid candidate name",
                    "code": "INVALID_CANDIDATE"
                }
            )
        
        # Step 5: Generate/verify device fingerprint
        device_fingerprint_data = {
            "user_agent": vote_request.user_agent or request.headers.get("User-Agent", ""),
            "screen_resolution": vote_request.screen_resolution or "",
            "timezone": vote_request.timezone or "",
            "language": vote_request.language or request.headers.get("Accept-Language", ""),
            "platform": vote_request.platform or ""
        }
        device_fingerprint = generate_device_fingerprint(device_fingerprint_data)
        
        # Use provided fingerprint if available, otherwise use generated one
        fingerprint_to_use = vote_request.deviceFingerprint or device_fingerprint
        
        # Step 6: Get or create device token
        device_token_result = get_or_create_device_token(
            db,
            fingerprint_to_use,
            ip_address
        )
        
        if device_token_result.get("error"):
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": device_token_result["error"],
                    "code": "DEVICE_BLOCKED"
                }
            )
        
        device_token = device_token_result["token"]
        
        # If device token provided in request, verify it matches
        if vote_request.deviceToken and vote_request.deviceToken != device_token:
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": "Device token mismatch",
                    "code": "TOKEN_MISMATCH"
                }
            )
        
        # Step 7: Fraud detection
        user_agent = vote_request.user_agent or request.headers.get("User-Agent", "")
        fraud_check = detect_fraud(
            db,
            device_token,
            ip_address,
            user_agent,
            candidate.id
        )
        
        # Step 8: Verify CAPTCHA/SMS if provided
        if vote_request.verificationToken:
            if fraud_check.get("verification_type") == "CAPTCHA":
                if not verify_captcha(vote_request.verificationToken):
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "success": False,
                            "error": "CAPTCHA verification failed",
                            "code": "VERIFICATION_FAILED"
                        }
                    )
            elif fraud_check.get("verification_type") == "SMS":
                if not vote_request.smsCode or not vote_request.phoneNumber:
                    raise HTTPException(
                        status_code=400,
                        detail={
                            "success": False,
                            "error": "SMS code and phone number required",
                            "code": "MISSING_VERIFICATION"
                        }
                    )
                sms_verification = verify_sms_code(
                    db,
                    device_token,
                    vote_request.phoneNumber,
                    vote_request.smsCode,
                    candidate.last_name
                )
                if not sms_verification.get("valid"):
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "success": False,
                            "error": sms_verification.get("error", "SMS verification failed"),
                            "code": "VERIFICATION_FAILED"
                        }
                    )
        elif fraud_check.get("is_high_risk") and fraud_check.get("requires_verification"):
            # Return 403 with verification requirement
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": "Additional verification required",
                    "code": "VERIFICATION_REQUIRED",
                    "requiresVerification": True,
                    "verificationType": fraud_check.get("verification_type"),
                    "riskScore": fraud_check.get("risk_score")
                }
            )
        
        # Step 9: Validate vote constraints
        vote_validation = validate_vote(db, device_token, candidate.id)
        if not vote_validation.get("valid"):
            if vote_validation.get("requires_verification"):
                raise HTTPException(
                    status_code=403,
                    detail={
                        "success": False,
                        "error": vote_validation.get("error"),
                        "code": vote_validation.get("code"),
                        "requiresVerification": True,
                        "verificationType": "CAPTCHA"
                    }
                )
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": vote_validation.get("error"),
                    "code": vote_validation.get("code")
                }
            )
        
        # Step 10: Record vote
        vote_id = str(uuid.uuid4())
        vote = Vote(
            id=vote_id,
            device_token=device_token,
            device_fingerprint_hash=fingerprint_to_use,
            candidate_id=candidate.id,
            ip_address=ip_address,
            user_agent=user_agent,
            is_verified=fraud_check.get("requires_verification", False),
            verification_type=fraud_check.get("verification_type")
        )
        db.add(vote)
        
        # Step 11: Update device token vote count
        device_token_obj = db.query(DeviceToken).filter(DeviceToken.token == device_token).first()
        if device_token_obj:
            device_token_obj.total_votes += 1
            device_token_obj.last_seen = datetime.utcnow()
        
        db.commit()
        
        # Step 12: Return success
        return VoteResponse(
            success=True,
            message="Vote recorded successfully",
            deviceToken=device_token,
            votesRemaining=vote_validation.get("votes_remaining")
        )
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": "Internal server error",
                "code": "SERVER_ERROR"
            }
        )


```

```python
"""
Vote API endpoints
"""
import uuid
from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.database import get_db, Vote, DeviceToken
from app.utils.candidate import normalize_candidate_name, validate_candidate
from app.utils.device import generate_device_fingerprint, get_or_create_device_token
from app.utils.vote import validate_vote
from app.utils.fraud import detect_fraud
from app.utils.rate_limit import check_rate_limit
from app.utils.verification import verify_captcha, verify_sms_code

router = APIRouter()

class VoteRequest(BaseModel):
    candidateLastName: str
    deviceToken: Optional[str] = None
    deviceFingerprint: str
    user_agent: Optional[str] = None
    screen_resolution: Optional[str] = None
    timezone: Optional[str] = None
    language: Optional[str] = None
    platform: Optional[str] = None
    verificationToken: Optional[str] = None
    verificationType: Optional[str] = None
    smsCode: Optional[str] = None
    phoneNumber: Optional[str] = None

class VoteResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    deviceToken: Optional[str] = None
    votesRemaining: Optional[int] = None
    error: Optional[str] = None
    code: Optional[str] = None
    requiresVerification: Optional[bool] = None
    verificationType: Optional[str] = None
    riskScore: Optional[int] = None

def get_client_ip(request: Request) -> str:
    """Extract client IP address from request"""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

@router.post("/vote", response_model=VoteResponse)
async def submit_vote(
    vote_request: VoteRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Submit a vote for a contestant
    """
    try:
        ip_address = get_client_ip(request)
        rate_limit_check = check_rate_limit(db, ip_address, "/api/vote")
        if not rate_limit_check.get("allowed"):
            raise HTTPException(
                status_code=429,
                detail={
                    "success": False,
                    "error": "Too many requests. Please try again later.",
                    "code": "RATE_LIMIT_EXCEEDED",
                    "retryAfter": rate_limit_check.get("retry_after", 60)
                }
            )
        
        if not vote_request.candidateLastName or not vote_request.candidateLastName.strip():
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "Invalid input: candidate last name is required",
                    "code": "INVALID_INPUT"
                }
            )
        
        normalized_name = normalize_candidate_name(vote_request.candidateLastName)
        candidate = validate_candidate(db, normalized_name)
        if not candidate:
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "error": "Invalid candidate name",
                    "code": "INVALID_CANDIDATE"
                }
            )
        
        device_fingerprint_data = {
            "user_agent": vote_request.user_agent or request.headers.get("User-Agent", ""),
            "screen_resolution": vote_request.screen_resolution or "",
            "timezone": vote_request.timezone or "",
            "language": vote_request.language or request.headers.get("Accept-Language", ""),
            "platform": vote_request.platform or ""
        }
        device_fingerprint = generate_device_fingerprint(device_fingerprint_data)
        fingerprint_to_use = vote_request.deviceFingerprint or device_fingerprint
        
        device_token_result = get_or_create_device_token(
            db,
            fingerprint_to_use,
            ip_address
        )
        
        if device_token_result.get("error"):
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": device_token_result["error"],
                    "code": "DEVICE_BLOCKED"
                }
            )
        
        device_token = device_token_result["token"]
        
        if vote_request.deviceToken and vote_request.deviceToken != device_token:
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": "Device token mismatch",
                    "code": "TOKEN_MISMATCH"
                }
            )
        
        user_agent = vote_request.user_agent or request.headers.get("User-Agent", "")
        fraud_check = detect_fraud(
            db,
            device_token,
            ip_address,
            user_agent,
            candidate.id
        )
        
        if vote_request.verificationToken:
            if fraud_check.get("verification_type") == "CAPTCHA":
                if not verify_captcha(vote_request.verificationToken):
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "success": False,
                            "error": "CAPTCHA verification failed",
                            "code": "VERIFICATION_FAILED"
                        }
                    )
            elif fraud_check.get("verification_type") == "SMS":
                if not vote_request.smsCode or not vote_request.phoneNumber:
                    raise HTTPException(
                        status_code=400,
                        detail={
                            "success": False,
                            "error": "SMS code and phone number required",
                            "code": "MISSING_VERIFICATION"
                        }
                    )
                sms_verification = verify_sms_code(
                    db,
                    device_token,
                    vote_request.phoneNumber,
                    vote_request.smsCode,
                    candidate.last_name
                )
                if not sms_verification.get("valid"):
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "success": False,
                            "error": sms_verification.get("error", "SMS verification failed"),
                            "code": "VERIFICATION_FAILED"
                        }
                    )
        elif fraud_check.get("is_high_risk") and fraud_check.get("requires_verification"):
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": "Additional verification required",
                    "code": "VERIFICATION_REQUIRED",
                    "requiresVerification": True,
                    "verificationType": fraud_check.get("verification_type"),
                    "riskScore": fraud_check.get("risk_score")
                }
            )
        
        vote_validation = validate_vote(db, device_token, candidate.id)
        if not vote_validation.get("valid"):
            if vote_validation.get("requires_verification"):
                raise HTTPException(
                    status_code=403,
                    detail={
                        "success": False,
                        "error": vote_validation.get("error"),
                        "code": vote_validation.get("code"),
                        "requiresVerification": True,
                        "verificationType": "CAPTCHA"
                    }
                )
            raise HTTPException(
                status_code=403,
                detail={
                    "success": False,
                    "error": vote_validation.get("error"),
                    "code": vote_validation.get("code")
                }
            )
        
        vote_id = str(uuid.uuid4())
        vote = Vote(
            id=vote_id,
            device_token=device_token,
            device_fingerprint_hash=fingerprint_to_use,
            candidate_id=candidate.id,
            ip_address=ip_address,
            user_agent=user_agent,
            is_verified=fraud_check.get("requires_verification", False),
            verification_type=fraud_check.get("verification_type")
        )
        db.add(vote)
        
        device_token_obj = db.query(DeviceToken).filter(DeviceToken.token == device_token).first()
        if device_token_obj:
            device_token_obj.total_votes += 1
            device_token_obj.last_seen = datetime.utcnow()
        
        db.commit()
        
        return VoteResponse(
            success=True,
            message="Vote recorded successfully",
            deviceToken=device_token,
            votesRemaining=vote_validation.get("votes_remaining")
        )
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": "Internal server error",
                "code": "SERVER_ERROR"
            }
        )


```

```python
"""
FastAPI application for America's Got Talent Voting System
"""
from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn
from typing import Optional

from app.database import init_db, get_db
from app.routes import votes, candidates, verification
from app.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup"""
    init_db()
    yield

app = FastAPI(
    title="America's Got Talent Voting API",
    description="Secure voting system with fraud detection",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(votes.router, prefix="/api", tags=["votes"])
app.include_router(candidates.router, prefix="/api", tags=["candidates"])
app.include_router(verification.router, prefix="/api", tags=["verification"])

@app.get("/")
async def root():
    return {"message": "America's Got Talent Voting API", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


```

```javascript
import axios from 'axios'
import CryptoJS from 'crypto-js'

const API_BASE_URL = '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
})

/**
 * Generate device fingerprint hash
 */
export function generateDeviceFingerprint() {
  const userAgent = navigator.userAgent
  const screenResolution = `${window.screen.width}x${window.screen.height}`
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone
  const language = navigator.language
  const platform = navigator.platform

  // Create fingerprint string
  const fingerprintString = `${userAgent}|${screenResolution}|${timezone}|${language}|${platform}`

  // Hash using SHA-256
  const fingerprintHash = CryptoJS.SHA256(fingerprintString).toString()

  return fingerprintHash
}

/**
 * Submit a vote
 */
export async function submitVote(voteData) {
  try {
    const response = await api.post('/vote', voteData)
    return response.data
  } catch (error) {
    throw error
  }
}

/**
 * Get list of candidates
 */
export async function getCandidates() {
  try {
    const response = await api.get('/candidates')
    return response.data
  } catch (error) {
    throw error
  }
}

export default api


```

```javascript
import axios from 'axios'
import CryptoJS from 'crypto-js'

const API_BASE_URL = '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
})

export function generateDeviceFingerprint() {
  const userAgent = navigator.userAgent
  const screenResolution = `${window.screen.width}x${window.screen.height}`
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone
  const language = navigator.language
  const platform = navigator.platform

  const fingerprintString = `${userAgent}|${screenResolution}|${timezone}|${language}|${platform}`
  const fingerprintHash = CryptoJS.SHA256(fingerprintString).toString()

  return fingerprintHash
}

export async function submitVote(voteData) {
  try {
    const response = await api.post('/vote', voteData)
    return response.data
  } catch (error) {
    throw error
  }
}

export async function getCandidates() {
  try {
    const response = await api.get('/candidates')
    return response.data
  } catch (error) {
    throw error
  }
}

export default api


```

```javascriptreact
import React, { useState, useEffect, useRef } from 'react'
import { submitVote, generateDeviceFingerprint } from '../services/api'
import './VotingInterface.css'

const VotingInterface = () => {
  const [candidateName, setCandidateName] = useState('')
  const [deviceToken, setDeviceToken] = useState(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState(null)
  const [messageType, setMessageType] = useState(null)
  const inputRef = useRef(null)

  useEffect(() => {
    const savedToken = localStorage.getItem('deviceToken')
    if (savedToken) {
      setDeviceToken(savedToken)
    }

    if (inputRef.current) {
      inputRef.current.focus()
    }
  }, [])

  useEffect(() => {
    if (message) {
      const timer = setTimeout(() => {
        setMessage(null)
        setMessageType(null)
      }, 5000)
      return () => clearTimeout(timer)
    }
  }, [message])

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!candidateName.trim()) {
      showMessage('Please enter a candidate name', 'error')
      return
    }

    if (loading) return

    setLoading(true)
    setMessage(null)
    setMessageType(null)

    try {
      // Generate device fingerprint
      const fingerprint = generateDeviceFingerprint()

      // Submit vote
      const response = await submitVote({
        candidateLastName: candidateName.trim(),
        deviceToken: deviceToken,
        deviceFingerprint: fingerprint,
        user_agent: navigator.userAgent,
        screen_resolution: `${window.screen.width}x${window.screen.height}`,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        language: navigator.language,
        platform: navigator.platform
      })

      if (response.success) {
        showMessage('Vote successfully recorded!', 'success')
        
        // Save device token if provided
        if (response.deviceToken) {
          localStorage.setItem('deviceToken', response.deviceToken)
          setDeviceToken(response.deviceToken)
        }

        // Clear input on success
        setCandidateName('')

        // Re-focus input
        if (inputRef.current) {
          inputRef.current.focus()
        }
      } else {
        showMessage(response.error || 'An error occurred', 'error')
      }
    } catch (error) {
      let errorMessage = 'An error occurred while submitting your vote'
      
      if (error.response) {
        const errorData = error.response.data
        if (typeof errorData === 'object' && errorData.detail) {
          if (typeof errorData.detail === 'object') {
            errorMessage = errorData.detail.error || errorMessage
          } else {
            errorMessage = errorData.detail
          }
        } else if (errorData.error) {
          errorMessage = errorData.error
        }
      } else if (error.message) {
        errorMessage = error.message
      }

      // Handle verification requirements
      if (error.response?.status === 403) {
        const errorData = error.response.data
        if (errorData?.detail?.requiresVerification) {
          const verificationType = errorData.detail.verificationType
          if (verificationType === 'CAPTCHA') {
            errorMessage = 'CAPTCHA verification required. This feature is not yet implemented in the UI.'
          } else if (verificationType === 'SMS') {
            errorMessage = 'SMS verification required. This feature is not yet implemented in the UI.'
          }
        }
      }

      showMessage(errorMessage, 'error')
    } finally {
      setLoading(false)
    }
  }

  const showMessage = (text, type) => {
    setMessage(text)
    setMessageType(type)
  }

  const dismissMessage = () => {
    setMessage(null)
    setMessageType(null)
  }

  return (
    <div className="voting-interface">
      <div className="voting-header">
        <h1>America's Got Talent - Voting</h1>
      </div>

      <form onSubmit={handleSubmit} className="voting-form">
        {message && (
          <div className={`message ${messageType}`}>
            <span className="message-icon">
              {messageType === 'success' ? '✓' : '✗'}
            </span>
            <span className="message-text">{message}</span>
            <button
              type="button"
              className="message-dismiss"
              onClick={dismissMessage}
              aria-label="Dismiss message"
            >
              ×
            </button>
          </div>
        )}

        <div className="form-group">
          <label htmlFor="candidate-name">Enter Contestant's Last Name:</label>
          <input
            ref={inputRef}
            id="candidate-name"
            type="text"
            value={candidateName}
            onChange={(e) => setCandidateName(e.target.value)}
            placeholder="Enter last name"
            maxLength={50}
            disabled={loading}
            autoFocus
          />
        </div>

        <button
          type="submit"
          className="submit-button"
          disabled={loading || !candidateName.trim()}
        >
          {loading ? (
            <>
              <span className="spinner"></span>
              Submitting...
            </>
          ) : (
            'Submit Vote'
          )}
        </button>
      </form>
    </div>
  )
}

export default VotingInterface


```

```javascriptreact
import React, { useState, useEffect, useRef } from 'react'
import { submitVote, generateDeviceFingerprint } from '../services/api'
import './VotingInterface.css'

const VotingInterface = () => {
  const [candidateName, setCandidateName] = useState('')
  const [deviceToken, setDeviceToken] = useState(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState(null)
  const [messageType, setMessageType] = useState(null)
  const inputRef = useRef(null)

  useEffect(() => {
    const savedToken = localStorage.getItem('deviceToken')
    if (savedToken) {
      setDeviceToken(savedToken)
    }

    if (inputRef.current) {
      inputRef.current.focus()
    }
  }, [])

  useEffect(() => {
    if (message) {
      const timer = setTimeout(() => {
        setMessage(null)
        setMessageType(null)
      }, 5000)
      return () => clearTimeout(timer)
    }
  }, [message])

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!candidateName.trim()) {
      showMessage('Please enter a candidate name', 'error')
      return
    }

    if (loading) return

    setLoading(true)
    setMessage(null)
    setMessageType(null)

    try {
      const fingerprint = generateDeviceFingerprint()

      const response = await submitVote({
        candidateLastName: candidateName.trim(),
        deviceToken: deviceToken,
        deviceFingerprint: fingerprint,
        user_agent: navigator.userAgent,
        screen_resolution: `${window.screen.width}x${window.screen.height}`,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        language: navigator.language,
        platform: navigator.platform
      })

      if (response.success) {
        showMessage('Vote successfully recorded!', 'success')
        
        // Save device token if provided
        if (response.deviceToken) {
          localStorage.setItem('deviceToken', response.deviceToken)
          setDeviceToken(response.deviceToken)
        }

        // Clear input on success
        setCandidateName('')

        // Re-focus input
        if (inputRef.current) {
          inputRef.current.focus()
        }
      } else {
        showMessage(response.error || 'An error occurred', 'error')
      }
    } catch (error) {
      let errorMessage = 'An error occurred while submitting your vote'
      
      if (error.response) {
        const errorData = error.response.data
        if (typeof errorData === 'object' && errorData.detail) {
          if (typeof errorData.detail === 'object') {
            errorMessage = errorData.detail.error || errorMessage
          } else {
            errorMessage = errorData.detail
          }
        } else if (errorData.error) {
          errorMessage = errorData.error
        }
      } else if (error.message) {
        errorMessage = error.message
      }

      // Handle verification requirements
      if (error.response?.status === 403) {
        const errorData = error.response.data
        if (errorData?.detail?.requiresVerification) {
          const verificationType = errorData.detail.verificationType
          if (verificationType === 'CAPTCHA') {
            errorMessage = 'CAPTCHA verification required. This feature is not yet implemented in the UI.'
          } else if (verificationType === 'SMS') {
            errorMessage = 'SMS verification required. This feature is not yet implemented in the UI.'
          }
        }
      }

      showMessage(errorMessage, 'error')
    } finally {
      setLoading(false)
    }
  }

  const showMessage = (text, type) => {
    setMessage(text)
    setMessageType(type)
  }

  const dismissMessage = () => {
    setMessage(null)
    setMessageType(null)
  }

  return (
    <div className="voting-interface">
      <div className="voting-header">
        <h1>America's Got Talent - Voting</h1>
      </div>

      <form onSubmit={handleSubmit} className="voting-form">
        {message && (
          <div className={`message ${messageType}`}>
            <span className="message-icon">
              {messageType === 'success' ? '✓' : '✗'}
            </span>
            <span className="message-text">{message}</span>
            <button
              type="button"
              className="message-dismiss"
              onClick={dismissMessage}
              aria-label="Dismiss message"
            >
              ×
            </button>
          </div>
        )}

        <div className="form-group">
          <label htmlFor="candidate-name">Enter Contestant's Last Name:</label>
          <input
            ref={inputRef}
            id="candidate-name"
            type="text"
            value={candidateName}
            onChange={(e) => setCandidateName(e.target.value)}
            placeholder="Enter last name"
            maxLength={50}
            disabled={loading}
            autoFocus
          />
        </div>

        <button
          type="submit"
          className="submit-button"
          disabled={loading || !candidateName.trim()}
        >
          {loading ? (
            <>
              <span className="spinner"></span>
              Submitting...
            </>
          ) : (
            'Submit Vote'
          )}
        </button>
      </form>
    </div>
  )
}

export default VotingInterface


```

```javascriptreact
import React, { useState, useEffect, useRef } from 'react'
import { submitVote, generateDeviceFingerprint } from '../services/api'
import './VotingInterface.css'

const VotingInterface = () => {
  const [candidateName, setCandidateName] = useState('')
  const [deviceToken, setDeviceToken] = useState(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState(null)
  const [messageType, setMessageType] = useState(null)
  const inputRef = useRef(null)

  useEffect(() => {
    const savedToken = localStorage.getItem('deviceToken')
    if (savedToken) {
      setDeviceToken(savedToken)
    }

    if (inputRef.current) {
      inputRef.current.focus()
    }
  }, [])

  useEffect(() => {
    if (message) {
      const timer = setTimeout(() => {
        setMessage(null)
        setMessageType(null)
      }, 5000)
      return () => clearTimeout(timer)
    }
  }, [message])

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!candidateName.trim()) {
      showMessage('Please enter a candidate name', 'error')
      return
    }

    if (loading) return

    setLoading(true)
    setMessage(null)
    setMessageType(null)

    try {
      const fingerprint = generateDeviceFingerprint()

      const response = await submitVote({
        candidateLastName: candidateName.trim(),
        deviceToken: deviceToken,
        deviceFingerprint: fingerprint,
        user_agent: navigator.userAgent,
        screen_resolution: `${window.screen.width}x${window.screen.height}`,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        language: navigator.language,
        platform: navigator.platform
      })

      if (response.success) {
        showMessage('Vote successfully recorded!', 'success')
        
        if (response.deviceToken) {
          localStorage.setItem('deviceToken', response.deviceToken)
          setDeviceToken(response.deviceToken)
        }

        setCandidateName('')

        if (inputRef.current) {
          inputRef.current.focus()
        }
      } else {
        showMessage(response.error || 'An error occurred', 'error')
      }
    } catch (error) {
      let errorMessage = 'An error occurred while submitting your vote'
      
      if (error.response) {
        const errorData = error.response.data
        if (typeof errorData === 'object' && errorData.detail) {
          if (typeof errorData.detail === 'object') {
            errorMessage = errorData.detail.error || errorMessage
          } else {
            errorMessage = errorData.detail
          }
        } else if (errorData.error) {
          errorMessage = errorData.error
        }
      } else if (error.message) {
        errorMessage = error.message
      }

      // Handle verification requirements
      if (error.response?.status === 403) {
        const errorData = error.response.data
        if (errorData?.detail?.requiresVerification) {
          const verificationType = errorData.detail.verificationType
          if (verificationType === 'CAPTCHA') {
            errorMessage = 'CAPTCHA verification required. This feature is not yet implemented in the UI.'
          } else if (verificationType === 'SMS') {
            errorMessage = 'SMS verification required. This feature is not yet implemented in the UI.'
          }
        }
      }

      showMessage(errorMessage, 'error')
    } finally {
      setLoading(false)
    }
  }

  const showMessage = (text, type) => {
    setMessage(text)
    setMessageType(type)
  }

  const dismissMessage = () => {
    setMessage(null)
    setMessageType(null)
  }

  return (
    <div className="voting-interface">
      <div className="voting-header">
        <h1>America's Got Talent - Voting</h1>
      </div>

      <form onSubmit={handleSubmit} className="voting-form">
        {message && (
          <div className={`message ${messageType}`}>
            <span className="message-icon">
              {messageType === 'success' ? '✓' : '✗'}
            </span>
            <span className="message-text">{message}</span>
            <button
              type="button"
              className="message-dismiss"
              onClick={dismissMessage}
              aria-label="Dismiss message"
            >
              ×
            </button>
          </div>
        )}

        <div className="form-group">
          <label htmlFor="candidate-name">Enter Contestant's Last Name:</label>
          <input
            ref={inputRef}
            id="candidate-name"
            type="text"
            value={candidateName}
            onChange={(e) => setCandidateName(e.target.value)}
            placeholder="Enter last name"
            maxLength={50}
            disabled={loading}
            autoFocus
          />
        </div>

        <button
          type="submit"
          className="submit-button"
          disabled={loading || !candidateName.trim()}
        >
          {loading ? (
            <>
              <span className="spinner"></span>
              Submitting...
            </>
          ) : (
            'Submit Vote'
          )}
        </button>
      </form>
    </div>
  )
}

export default VotingInterface


```

```javascriptreact
import React, { useState, useEffect, useRef } from 'react'
import { submitVote, generateDeviceFingerprint } from '../services/api'
import './VotingInterface.css'

const VotingInterface = () => {
  const [candidateName, setCandidateName] = useState('')
  const [deviceToken, setDeviceToken] = useState(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState(null)
  const [messageType, setMessageType] = useState(null)
  const inputRef = useRef(null)

  useEffect(() => {
    const savedToken = localStorage.getItem('deviceToken')
    if (savedToken) {
      setDeviceToken(savedToken)
    }

    if (inputRef.current) {
      inputRef.current.focus()
    }
  }, [])

  useEffect(() => {
    if (message) {
      const timer = setTimeout(() => {
        setMessage(null)
        setMessageType(null)
      }, 5000)
      return () => clearTimeout(timer)
    }
  }, [message])

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!candidateName.trim()) {
      showMessage('Please enter a candidate name', 'error')
      return
    }

    if (loading) return

    setLoading(true)
    setMessage(null)
    setMessageType(null)

    try {
      const fingerprint = generateDeviceFingerprint()

      const response = await submitVote({
        candidateLastName: candidateName.trim(),
        deviceToken: deviceToken,
        deviceFingerprint: fingerprint,
        user_agent: navigator.userAgent,
        screen_resolution: `${window.screen.width}x${window.screen.height}`,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        language: navigator.language,
        platform: navigator.platform
      })

      if (response.success) {
        showMessage('Vote successfully recorded!', 'success')
        
        if (response.deviceToken) {
          localStorage.setItem('deviceToken', response.deviceToken)
          setDeviceToken(response.deviceToken)
        }

        setCandidateName('')

        if (inputRef.current) {
          inputRef.current.focus()
        }
      } else {
        showMessage(response.error || 'An error occurred', 'error')
      }
    } catch (error) {
      let errorMessage = 'An error occurred while submitting your vote'
      
      if (error.response) {
        const errorData = error.response.data
        if (typeof errorData === 'object' && errorData.detail) {
          if (typeof errorData.detail === 'object') {
            errorMessage = errorData.detail.error || errorMessage
          } else {
            errorMessage = errorData.detail
          }
        } else if (errorData.error) {
          errorMessage = errorData.error
        }
      } else if (error.message) {
        errorMessage = error.message
      }

      if (error.response?.status === 403) {
        const errorData = error.response.data
        if (errorData?.detail?.requiresVerification) {
          const verificationType = errorData.detail.verificationType
          if (verificationType === 'CAPTCHA') {
            errorMessage = 'CAPTCHA verification required. This feature is not yet implemented in the UI.'
          } else if (verificationType === 'SMS') {
            errorMessage = 'SMS verification required. This feature is not yet implemented in the UI.'
          }
        }
      }

      showMessage(errorMessage, 'error')
    } finally {
      setLoading(false)
    }
  }

  const showMessage = (text, type) => {
    setMessage(text)
    setMessageType(type)
  }

  const dismissMessage = () => {
    setMessage(null)
    setMessageType(null)
  }

  return (
    <div className="voting-interface">
      <div className="voting-header">
        <h1>America's Got Talent - Voting</h1>
      </div>

      <form onSubmit={handleSubmit} className="voting-form">
        {message && (
          <div className={`message ${messageType}`}>
            <span className="message-icon">
              {messageType === 'success' ? '✓' : '✗'}
            </span>
            <span className="message-text">{message}</span>
            <button
              type="button"
              className="message-dismiss"
              onClick={dismissMessage}
              aria-label="Dismiss message"
            >
              ×
            </button>
          </div>
        )}

        <div className="form-group">
          <label htmlFor="candidate-name">Enter Contestant's Last Name:</label>
          <input
            ref={inputRef}
            id="candidate-name"
            type="text"
            value={candidateName}
            onChange={(e) => setCandidateName(e.target.value)}
            placeholder="Enter last name"
            maxLength={50}
            disabled={loading}
            autoFocus
          />
        </div>

        <button
          type="submit"
          className="submit-button"
          disabled={loading || !candidateName.trim()}
        >
          {loading ? (
            <>
              <span className="spinner"></span>
              Submitting...
            </>
          ) : (
            'Submit Vote'
          )}
        </button>
      </form>
    </div>
  )
}

export default VotingInterface


```


Removed unnecessary comments. Checking for linting errors:



Removed unnecessary comments from the codebase. Kept:

1. **Function/class docstrings** — API documentation
2. **Important contextual comments** — e.g., notes about mock implementations for CAPTCHA/SMS that will need production updates

Removed:
- Step-by-step inline comments (e.g., "Step 1", "Step 2")
- Obvious comments that repeat what the code shows
- Redundant comments about simple operations
- Empty package init file comments

The code is cleaner and easier to read while preserving important documentation. No linting errors were introduced.

---

**User**

i need to insert a few data into db  for test

---

**Cursor**


Creating a script to insert test data into the database.


```python
"""
Script to seed test data into the database
"""
from app.database import init_db, SessionLocal, Candidate, DeviceToken, Vote
from datetime import datetime, timedelta
import uuid
import hashlib

def seed_candidates():
    """Add test candidates to the database"""
    db = SessionLocal()
    try:
        candidates_data = [
            {"first_name": "John", "last_name": "Smith", "normalized_last_name": "smith"},
            {"first_name": "Jane", "last_name": "Doe", "normalized_last_name": "doe"},
            {"first_name": "Michael", "last_name": "Johnson", "normalized_last_name": "johnson"},
            {"first_name": "Sarah", "last_name": "Williams", "normalized_last_name": "williams"},
            {"first_name": "David", "last_name": "Brown", "normalized_last_name": "brown"},
            {"first_name": "Emily", "last_name": "Davis", "normalized_last_name": "davis"},
            {"first_name": "James", "last_name": "Miller", "normalized_last_name": "miller"},
            {"first_name": "Olivia", "last_name": "Wilson", "normalized_last_name": "wilson"},
        ]
        
        for candidate_data in candidates_data:
            existing = db.query(Candidate).filter(
                Candidate.normalized_last_name == candidate_data["normalized_last_name"]
            ).first()
            
            if not existing:
                candidate = Candidate(**candidate_data)
                db.add(candidate)
                print(f"Added candidate: {candidate_data['first_name']} {candidate_data['last_name']}")
        
        db.commit()
        print(f"\n✓ Candidates seeded successfully")
    except Exception as e:
        print(f"Error seeding candidates: {e}")
        db.rollback()
    finally:
        db.close()

def seed_device_tokens():
    """Add test device tokens to the database"""
    db = SessionLocal()
    try:
        device_data = [
            {
                "device_fingerprint_hash": hashlib.sha256(b"device1").hexdigest(),
                "ip_address": "192.168.1.100",
                "total_votes": 0,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device2").hexdigest(),
                "ip_address": "192.168.1.101",
                "total_votes": 2,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device3").hexdigest(),
                "ip_address": "192.168.1.102",
                "total_votes": 3,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device4_blocked").hexdigest(),
                "ip_address": "192.168.1.103",
                "total_votes": 0,
                "is_blocked": True,
                "block_reason": "Fraud detected"
            }
        ]
        
        for device_info in device_data:
            existing = db.query(DeviceToken).filter(
                DeviceToken.device_fingerprint_hash == device_info["device_fingerprint_hash"]
            ).first()
            
            if not existing:
                token = str(uuid.uuid4())
                device_token = DeviceToken(
                    token=token,
                    device_fingerprint_hash=device_info["device_fingerprint_hash"],
                    ip_address=device_info["ip_address"],
                    first_seen=datetime.utcnow() - timedelta(days=1),
                    last_seen=datetime.utcnow(),
                    total_votes=device_info["total_votes"],
                    is_blocked=device_info["is_blocked"],
                    block_reason=device_info.get("block_reason")
                )
                db.add(device_token)
                print(f"Added device token: {token[:8]}... (votes: {device_info['total_votes']}, blocked: {device_info['is_blocked']})")
        
        db.commit()
        print(f"\n✓ Device tokens seeded successfully")
    except Exception as e:
        print(f"Error seeding device tokens: {e}")
        db.rollback()
    finally:
        db.close()

def seed_votes():
    """Add test votes to the database"""
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        device_tokens = db.query(DeviceToken).filter(DeviceToken.is_blocked == False).all()
        
        if not candidates:
            print("No candidates found. Please seed candidates first.")
            return
        
        if not device_tokens:
            print("No device tokens found. Please seed device tokens first.")
            return
        
        votes_data = []
        
        device1 = device_tokens[0] if len(device_tokens) > 0 else None
        device2 = device_tokens[1] if len(device_tokens) > 1 else None
        
        if device1:
            votes_data.append({
                "device_token": device1.token,
                "device_fingerprint_hash": device1.device_fingerprint_hash,
                "candidate_id": candidates[0].id,
                "ip_address": device1.ip_address,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(hours=2),
                "is_verified": False
            })
            
            if len(candidates) > 1:
                votes_data.append({
                    "device_token": device1.token,
                    "device_fingerprint_hash": device1.device_fingerprint_hash,
                    "candidate_id": candidates[1].id,
                    "ip_address": device1.ip_address,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "created_at": datetime.utcnow() - timedelta(hours=1),
                    "is_verified": False
                })
        
        if device2 and len(candidates) > 2:
            votes_data.append({
                "device_token": device2.token,
                "device_fingerprint_hash": device2.device_fingerprint_hash,
                "candidate_id": candidates[2].id,
                "ip_address": device2.ip_address,
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(minutes=30),
                "is_verified": True,
                "verification_type": "CAPTCHA"
            })
        
        for vote_data in votes_data:
            existing = db.query(Vote).filter(
                Vote.device_token == vote_data["device_token"],
                Vote.candidate_id == vote_data["candidate_id"]
            ).first()
            
            if not existing:
                vote = Vote(
                    id=str(uuid.uuid4()),
                    **vote_data
                )
                db.add(vote)
                candidate = next(c for c in candidates if c.id == vote_data["candidate_id"])
                print(f"Added vote: Device {vote_data['device_token'][:8]}... -> {candidate.last_name}")
        
        db.commit()
        print(f"\n✓ Votes seeded successfully")
    except Exception as e:
        print(f"Error seeding votes: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    """Main function to seed all test data"""
    print("Initializing database...")
    init_db()
    
    print("\n" + "="*50)
    print("Seeding test data...")
    print("="*50 + "\n")
    
    print("1. Seeding candidates...")
    seed_candidates()
    
    print("\n2. Seeding device tokens...")
    seed_device_tokens()
    
    print("\n3. Seeding votes...")
    seed_votes()
    
    print("\n" + "="*50)
    print("✓ All test data seeded successfully!")
    print("="*50)

if __name__ == "__main__":
    main()

```

```markdown
# Backend - FastAPI Voting System

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Database

The SQLite database (`voting.db`) will be created automatically on first run. The database is seeded with sample candidates.

### Seeding Test Data

To add more test data (candidates, device tokens, votes), run:

```bash
python seed_data.py
```

This will add:
- Additional test candidates
- Sample device tokens with different vote counts
- Test votes for various scenarios

## Environment Variables

Create a `.env` file in the backend directory to override default settings:

```
DATABASE_URL=sqlite:///./voting.db
RATE_LIMIT_WINDOW_SECONDS=60
RATE_LIMIT_MAX_REQUESTS=10
MAX_VOTES_PER_DEVICE=3
FRAUD_RISK_SCORE_CAPTCHA=40
FRAUD_RISK_SCORE_SMS=70
```


```


Creating a seeding script to insert test data into the database:



Fixing the Unicode encoding issue and deprecation warnings:


```python
"""
Script to seed test data into the database
"""
from app.database import init_db, SessionLocal, Candidate, DeviceToken, Vote
from datetime import datetime, timedelta, timezone
import uuid
import hashlib
import sys

def seed_candidates():
    """Add test candidates to the database"""
    db = SessionLocal()
    try:
        candidates_data = [
            {"first_name": "John", "last_name": "Smith", "normalized_last_name": "smith"},
            {"first_name": "Jane", "last_name": "Doe", "normalized_last_name": "doe"},
            {"first_name": "Michael", "last_name": "Johnson", "normalized_last_name": "johnson"},
            {"first_name": "Sarah", "last_name": "Williams", "normalized_last_name": "williams"},
            {"first_name": "David", "last_name": "Brown", "normalized_last_name": "brown"},
            {"first_name": "Emily", "last_name": "Davis", "normalized_last_name": "davis"},
            {"first_name": "James", "last_name": "Miller", "normalized_last_name": "miller"},
            {"first_name": "Olivia", "last_name": "Wilson", "normalized_last_name": "wilson"},
        ]
        
        for candidate_data in candidates_data:
            existing = db.query(Candidate).filter(
                Candidate.normalized_last_name == candidate_data["normalized_last_name"]
            ).first()
            
            if not existing:
                candidate = Candidate(**candidate_data)
                db.add(candidate)
                print(f"Added candidate: {candidate_data['first_name']} {candidate_data['last_name']}")
        
        db.commit()
        print(f"\n✓ Candidates seeded successfully")
    except Exception as e:
        print(f"Error seeding candidates: {e}")
        db.rollback()
    finally:
        db.close()

def seed_device_tokens():
    """Add test device tokens to the database"""
    db = SessionLocal()
    try:
        device_data = [
            {
                "device_fingerprint_hash": hashlib.sha256(b"device1").hexdigest(),
                "ip_address": "192.168.1.100",
                "total_votes": 0,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device2").hexdigest(),
                "ip_address": "192.168.1.101",
                "total_votes": 2,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device3").hexdigest(),
                "ip_address": "192.168.1.102",
                "total_votes": 3,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device4_blocked").hexdigest(),
                "ip_address": "192.168.1.103",
                "total_votes": 0,
                "is_blocked": True,
                "block_reason": "Fraud detected"
            }
        ]
        
        for device_info in device_data:
            existing = db.query(DeviceToken).filter(
                DeviceToken.device_fingerprint_hash == device_info["device_fingerprint_hash"]
            ).first()
            
            if not existing:
                token = str(uuid.uuid4())
                device_token = DeviceToken(
                    token=token,
                    device_fingerprint_hash=device_info["device_fingerprint_hash"],
                    ip_address=device_info["ip_address"],
                    first_seen=datetime.utcnow() - timedelta(days=1),
                    last_seen=datetime.utcnow(),
                    total_votes=device_info["total_votes"],
                    is_blocked=device_info["is_blocked"],
                    block_reason=device_info.get("block_reason")
                )
                db.add(device_token)
                print(f"Added device token: {token[:8]}... (votes: {device_info['total_votes']}, blocked: {device_info['is_blocked']})")
        
        db.commit()
        print(f"\n✓ Device tokens seeded successfully")
    except Exception as e:
        print(f"Error seeding device tokens: {e}")
        db.rollback()
    finally:
        db.close()

def seed_votes():
    """Add test votes to the database"""
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        device_tokens = db.query(DeviceToken).filter(DeviceToken.is_blocked == False).all()
        
        if not candidates:
            print("No candidates found. Please seed candidates first.")
            return
        
        if not device_tokens:
            print("No device tokens found. Please seed device tokens first.")
            return
        
        votes_data = []
        
        device1 = device_tokens[0] if len(device_tokens) > 0 else None
        device2 = device_tokens[1] if len(device_tokens) > 1 else None
        
        if device1:
            votes_data.append({
                "device_token": device1.token,
                "device_fingerprint_hash": device1.device_fingerprint_hash,
                "candidate_id": candidates[0].id,
                "ip_address": device1.ip_address,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(hours=2),
                "is_verified": False
            })
            
            if len(candidates) > 1:
                votes_data.append({
                    "device_token": device1.token,
                    "device_fingerprint_hash": device1.device_fingerprint_hash,
                    "candidate_id": candidates[1].id,
                    "ip_address": device1.ip_address,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "created_at": datetime.utcnow() - timedelta(hours=1),
                    "is_verified": False
                })
        
        if device2 and len(candidates) > 2:
            votes_data.append({
                "device_token": device2.token,
                "device_fingerprint_hash": device2.device_fingerprint_hash,
                "candidate_id": candidates[2].id,
                "ip_address": device2.ip_address,
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(minutes=30),
                "is_verified": True,
                "verification_type": "CAPTCHA"
            })
        
        for vote_data in votes_data:
            existing = db.query(Vote).filter(
                Vote.device_token == vote_data["device_token"],
                Vote.candidate_id == vote_data["candidate_id"]
            ).first()
            
            if not existing:
                vote = Vote(
                    id=str(uuid.uuid4()),
                    **vote_data
                )
                db.add(vote)
                candidate = next(c for c in candidates if c.id == vote_data["candidate_id"])
                print(f"Added vote: Device {vote_data['device_token'][:8]}... -> {candidate.last_name}")
        
        db.commit()
        print(f"\n✓ Votes seeded successfully")
    except Exception as e:
        print(f"Error seeding votes: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    """Main function to seed all test data"""
    print("Initializing database...")
    init_db()
    
    print("\n" + "="*50)
    print("Seeding test data...")
    print("="*50 + "\n")
    
    print("1. Seeding candidates...")
    seed_candidates()
    
    print("\n2. Seeding device tokens...")
    seed_device_tokens()
    
    print("\n3. Seeding votes...")
    seed_votes()
    
    print("\n" + "="*50)
    print("✓ All test data seeded successfully!")
    print("="*50)

if __name__ == "__main__":
    main()


```

```python
"""
Script to seed test data into the database
"""
from app.database import init_db, SessionLocal, Candidate, DeviceToken, Vote
from datetime import datetime, timedelta, timezone
import uuid
import hashlib
import sys

def seed_candidates():
    """Add test candidates to the database"""
    db = SessionLocal()
    try:
        candidates_data = [
            {"first_name": "John", "last_name": "Smith", "normalized_last_name": "smith"},
            {"first_name": "Jane", "last_name": "Doe", "normalized_last_name": "doe"},
            {"first_name": "Michael", "last_name": "Johnson", "normalized_last_name": "johnson"},
            {"first_name": "Sarah", "last_name": "Williams", "normalized_last_name": "williams"},
            {"first_name": "David", "last_name": "Brown", "normalized_last_name": "brown"},
            {"first_name": "Emily", "last_name": "Davis", "normalized_last_name": "davis"},
            {"first_name": "James", "last_name": "Miller", "normalized_last_name": "miller"},
            {"first_name": "Olivia", "last_name": "Wilson", "normalized_last_name": "wilson"},
        ]
        
        for candidate_data in candidates_data:
            existing = db.query(Candidate).filter(
                Candidate.normalized_last_name == candidate_data["normalized_last_name"]
            ).first()
            
            if not existing:
                candidate = Candidate(**candidate_data)
                db.add(candidate)
                print(f"Added candidate: {candidate_data['first_name']} {candidate_data['last_name']}")
        
        db.commit()
        print(f"\n[OK] Candidates seeded successfully")
    except Exception as e:
        print(f"Error seeding candidates: {e}")
        db.rollback()
    finally:
        db.close()

def seed_device_tokens():
    """Add test device tokens to the database"""
    db = SessionLocal()
    try:
        device_data = [
            {
                "device_fingerprint_hash": hashlib.sha256(b"device1").hexdigest(),
                "ip_address": "192.168.1.100",
                "total_votes": 0,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device2").hexdigest(),
                "ip_address": "192.168.1.101",
                "total_votes": 2,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device3").hexdigest(),
                "ip_address": "192.168.1.102",
                "total_votes": 3,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device4_blocked").hexdigest(),
                "ip_address": "192.168.1.103",
                "total_votes": 0,
                "is_blocked": True,
                "block_reason": "Fraud detected"
            }
        ]
        
        for device_info in device_data:
            existing = db.query(DeviceToken).filter(
                DeviceToken.device_fingerprint_hash == device_info["device_fingerprint_hash"]
            ).first()
            
            if not existing:
                token = str(uuid.uuid4())
                device_token = DeviceToken(
                    token=token,
                    device_fingerprint_hash=device_info["device_fingerprint_hash"],
                    ip_address=device_info["ip_address"],
                    first_seen=datetime.utcnow() - timedelta(days=1),
                    last_seen=datetime.utcnow(),
                    total_votes=device_info["total_votes"],
                    is_blocked=device_info["is_blocked"],
                    block_reason=device_info.get("block_reason")
                )
                db.add(device_token)
                print(f"Added device token: {token[:8]}... (votes: {device_info['total_votes']}, blocked: {device_info['is_blocked']})")
        
        db.commit()
        print(f"\n✓ Device tokens seeded successfully")
    except Exception as e:
        print(f"Error seeding device tokens: {e}")
        db.rollback()
    finally:
        db.close()

def seed_votes():
    """Add test votes to the database"""
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        device_tokens = db.query(DeviceToken).filter(DeviceToken.is_blocked == False).all()
        
        if not candidates:
            print("No candidates found. Please seed candidates first.")
            return
        
        if not device_tokens:
            print("No device tokens found. Please seed device tokens first.")
            return
        
        votes_data = []
        
        device1 = device_tokens[0] if len(device_tokens) > 0 else None
        device2 = device_tokens[1] if len(device_tokens) > 1 else None
        
        if device1:
            votes_data.append({
                "device_token": device1.token,
                "device_fingerprint_hash": device1.device_fingerprint_hash,
                "candidate_id": candidates[0].id,
                "ip_address": device1.ip_address,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(hours=2),
                "is_verified": False
            })
            
            if len(candidates) > 1:
                votes_data.append({
                    "device_token": device1.token,
                    "device_fingerprint_hash": device1.device_fingerprint_hash,
                    "candidate_id": candidates[1].id,
                    "ip_address": device1.ip_address,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "created_at": datetime.utcnow() - timedelta(hours=1),
                    "is_verified": False
                })
        
        if device2 and len(candidates) > 2:
            votes_data.append({
                "device_token": device2.token,
                "device_fingerprint_hash": device2.device_fingerprint_hash,
                "candidate_id": candidates[2].id,
                "ip_address": device2.ip_address,
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(minutes=30),
                "is_verified": True,
                "verification_type": "CAPTCHA"
            })
        
        for vote_data in votes_data:
            existing = db.query(Vote).filter(
                Vote.device_token == vote_data["device_token"],
                Vote.candidate_id == vote_data["candidate_id"]
            ).first()
            
            if not existing:
                vote = Vote(
                    id=str(uuid.uuid4()),
                    **vote_data
                )
                db.add(vote)
                candidate = next(c for c in candidates if c.id == vote_data["candidate_id"])
                print(f"Added vote: Device {vote_data['device_token'][:8]}... -> {candidate.last_name}")
        
        db.commit()
        print(f"\n✓ Votes seeded successfully")
    except Exception as e:
        print(f"Error seeding votes: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    """Main function to seed all test data"""
    print("Initializing database...")
    init_db()
    
    print("\n" + "="*50)
    print("Seeding test data...")
    print("="*50 + "\n")
    
    print("1. Seeding candidates...")
    seed_candidates()
    
    print("\n2. Seeding device tokens...")
    seed_device_tokens()
    
    print("\n3. Seeding votes...")
    seed_votes()
    
    print("\n" + "="*50)
    print("✓ All test data seeded successfully!")
    print("="*50)

if __name__ == "__main__":
    main()


```

```python
"""
Script to seed test data into the database
"""
from app.database import init_db, SessionLocal, Candidate, DeviceToken, Vote
from datetime import datetime, timedelta, timezone
import uuid
import hashlib
import sys

def seed_candidates():
    """Add test candidates to the database"""
    db = SessionLocal()
    try:
        candidates_data = [
            {"first_name": "John", "last_name": "Smith", "normalized_last_name": "smith"},
            {"first_name": "Jane", "last_name": "Doe", "normalized_last_name": "doe"},
            {"first_name": "Michael", "last_name": "Johnson", "normalized_last_name": "johnson"},
            {"first_name": "Sarah", "last_name": "Williams", "normalized_last_name": "williams"},
            {"first_name": "David", "last_name": "Brown", "normalized_last_name": "brown"},
            {"first_name": "Emily", "last_name": "Davis", "normalized_last_name": "davis"},
            {"first_name": "James", "last_name": "Miller", "normalized_last_name": "miller"},
            {"first_name": "Olivia", "last_name": "Wilson", "normalized_last_name": "wilson"},
        ]
        
        for candidate_data in candidates_data:
            existing = db.query(Candidate).filter(
                Candidate.normalized_last_name == candidate_data["normalized_last_name"]
            ).first()
            
            if not existing:
                candidate = Candidate(**candidate_data)
                db.add(candidate)
                print(f"Added candidate: {candidate_data['first_name']} {candidate_data['last_name']}")
        
        db.commit()
        print(f"\n[OK] Candidates seeded successfully")
    except Exception as e:
        print(f"Error seeding candidates: {e}")
        db.rollback()
    finally:
        db.close()

def seed_device_tokens():
    """Add test device tokens to the database"""
    db = SessionLocal()
    try:
        device_data = [
            {
                "device_fingerprint_hash": hashlib.sha256(b"device1").hexdigest(),
                "ip_address": "192.168.1.100",
                "total_votes": 0,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device2").hexdigest(),
                "ip_address": "192.168.1.101",
                "total_votes": 2,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device3").hexdigest(),
                "ip_address": "192.168.1.102",
                "total_votes": 3,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device4_blocked").hexdigest(),
                "ip_address": "192.168.1.103",
                "total_votes": 0,
                "is_blocked": True,
                "block_reason": "Fraud detected"
            }
        ]
        
        for device_info in device_data:
            existing = db.query(DeviceToken).filter(
                DeviceToken.device_fingerprint_hash == device_info["device_fingerprint_hash"]
            ).first()
            
            if not existing:
                token = str(uuid.uuid4())
                device_token = DeviceToken(
                    token=token,
                    device_fingerprint_hash=device_info["device_fingerprint_hash"],
                    ip_address=device_info["ip_address"],
                    first_seen=datetime.utcnow() - timedelta(days=1),
                    last_seen=datetime.utcnow(),
                    total_votes=device_info["total_votes"],
                    is_blocked=device_info["is_blocked"],
                    block_reason=device_info.get("block_reason")
                )
                db.add(device_token)
                print(f"Added device token: {token[:8]}... (votes: {device_info['total_votes']}, blocked: {device_info['is_blocked']})")
        
        db.commit()
        print(f"\n[OK] Device tokens seeded successfully")
    except Exception as e:
        print(f"Error seeding device tokens: {e}")
        db.rollback()
    finally:
        db.close()

def seed_votes():
    """Add test votes to the database"""
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        device_tokens = db.query(DeviceToken).filter(DeviceToken.is_blocked == False).all()
        
        if not candidates:
            print("No candidates found. Please seed candidates first.")
            return
        
        if not device_tokens:
            print("No device tokens found. Please seed device tokens first.")
            return
        
        votes_data = []
        
        device1 = device_tokens[0] if len(device_tokens) > 0 else None
        device2 = device_tokens[1] if len(device_tokens) > 1 else None
        
        if device1:
            votes_data.append({
                "device_token": device1.token,
                "device_fingerprint_hash": device1.device_fingerprint_hash,
                "candidate_id": candidates[0].id,
                "ip_address": device1.ip_address,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(hours=2),
                "is_verified": False
            })
            
            if len(candidates) > 1:
                votes_data.append({
                    "device_token": device1.token,
                    "device_fingerprint_hash": device1.device_fingerprint_hash,
                    "candidate_id": candidates[1].id,
                    "ip_address": device1.ip_address,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "created_at": datetime.utcnow() - timedelta(hours=1),
                    "is_verified": False
                })
        
        if device2 and len(candidates) > 2:
            votes_data.append({
                "device_token": device2.token,
                "device_fingerprint_hash": device2.device_fingerprint_hash,
                "candidate_id": candidates[2].id,
                "ip_address": device2.ip_address,
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(minutes=30),
                "is_verified": True,
                "verification_type": "CAPTCHA"
            })
        
        for vote_data in votes_data:
            existing = db.query(Vote).filter(
                Vote.device_token == vote_data["device_token"],
                Vote.candidate_id == vote_data["candidate_id"]
            ).first()
            
            if not existing:
                vote = Vote(
                    id=str(uuid.uuid4()),
                    **vote_data
                )
                db.add(vote)
                candidate = next(c for c in candidates if c.id == vote_data["candidate_id"])
                print(f"Added vote: Device {vote_data['device_token'][:8]}... -> {candidate.last_name}")
        
        db.commit()
        print(f"\n✓ Votes seeded successfully")
    except Exception as e:
        print(f"Error seeding votes: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    """Main function to seed all test data"""
    print("Initializing database...")
    init_db()
    
    print("\n" + "="*50)
    print("Seeding test data...")
    print("="*50 + "\n")
    
    print("1. Seeding candidates...")
    seed_candidates()
    
    print("\n2. Seeding device tokens...")
    seed_device_tokens()
    
    print("\n3. Seeding votes...")
    seed_votes()
    
    print("\n" + "="*50)
    print("✓ All test data seeded successfully!")
    print("="*50)

if __name__ == "__main__":
    main()


```

```python
"""
Script to seed test data into the database
"""
from app.database import init_db, SessionLocal, Candidate, DeviceToken, Vote
from datetime import datetime, timedelta, timezone
import uuid
import hashlib
import sys

def seed_candidates():
    """Add test candidates to the database"""
    db = SessionLocal()
    try:
        candidates_data = [
            {"first_name": "John", "last_name": "Smith", "normalized_last_name": "smith"},
            {"first_name": "Jane", "last_name": "Doe", "normalized_last_name": "doe"},
            {"first_name": "Michael", "last_name": "Johnson", "normalized_last_name": "johnson"},
            {"first_name": "Sarah", "last_name": "Williams", "normalized_last_name": "williams"},
            {"first_name": "David", "last_name": "Brown", "normalized_last_name": "brown"},
            {"first_name": "Emily", "last_name": "Davis", "normalized_last_name": "davis"},
            {"first_name": "James", "last_name": "Miller", "normalized_last_name": "miller"},
            {"first_name": "Olivia", "last_name": "Wilson", "normalized_last_name": "wilson"},
        ]
        
        for candidate_data in candidates_data:
            existing = db.query(Candidate).filter(
                Candidate.normalized_last_name == candidate_data["normalized_last_name"]
            ).first()
            
            if not existing:
                candidate = Candidate(**candidate_data)
                db.add(candidate)
                print(f"Added candidate: {candidate_data['first_name']} {candidate_data['last_name']}")
        
        db.commit()
        print(f"\n[OK] Candidates seeded successfully")
    except Exception as e:
        print(f"Error seeding candidates: {e}")
        db.rollback()
    finally:
        db.close()

def seed_device_tokens():
    """Add test device tokens to the database"""
    db = SessionLocal()
    try:
        device_data = [
            {
                "device_fingerprint_hash": hashlib.sha256(b"device1").hexdigest(),
                "ip_address": "192.168.1.100",
                "total_votes": 0,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device2").hexdigest(),
                "ip_address": "192.168.1.101",
                "total_votes": 2,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device3").hexdigest(),
                "ip_address": "192.168.1.102",
                "total_votes": 3,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device4_blocked").hexdigest(),
                "ip_address": "192.168.1.103",
                "total_votes": 0,
                "is_blocked": True,
                "block_reason": "Fraud detected"
            }
        ]
        
        for device_info in device_data:
            existing = db.query(DeviceToken).filter(
                DeviceToken.device_fingerprint_hash == device_info["device_fingerprint_hash"]
            ).first()
            
            if not existing:
                token = str(uuid.uuid4())
                device_token = DeviceToken(
                    token=token,
                    device_fingerprint_hash=device_info["device_fingerprint_hash"],
                    ip_address=device_info["ip_address"],
                    first_seen=datetime.utcnow() - timedelta(days=1),
                    last_seen=datetime.utcnow(),
                    total_votes=device_info["total_votes"],
                    is_blocked=device_info["is_blocked"],
                    block_reason=device_info.get("block_reason")
                )
                db.add(device_token)
                print(f"Added device token: {token[:8]}... (votes: {device_info['total_votes']}, blocked: {device_info['is_blocked']})")
        
        db.commit()
        print(f"\n[OK] Device tokens seeded successfully")
    except Exception as e:
        print(f"Error seeding device tokens: {e}")
        db.rollback()
    finally:
        db.close()

def seed_votes():
    """Add test votes to the database"""
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        device_tokens = db.query(DeviceToken).filter(DeviceToken.is_blocked == False).all()
        
        if not candidates:
            print("No candidates found. Please seed candidates first.")
            return
        
        if not device_tokens:
            print("No device tokens found. Please seed device tokens first.")
            return
        
        votes_data = []
        
        device1 = device_tokens[0] if len(device_tokens) > 0 else None
        device2 = device_tokens[1] if len(device_tokens) > 1 else None
        
        if device1:
            votes_data.append({
                "device_token": device1.token,
                "device_fingerprint_hash": device1.device_fingerprint_hash,
                "candidate_id": candidates[0].id,
                "ip_address": device1.ip_address,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(hours=2),
                "is_verified": False
            })
            
            if len(candidates) > 1:
                votes_data.append({
                    "device_token": device1.token,
                    "device_fingerprint_hash": device1.device_fingerprint_hash,
                    "candidate_id": candidates[1].id,
                    "ip_address": device1.ip_address,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "created_at": datetime.utcnow() - timedelta(hours=1),
                    "is_verified": False
                })
        
        if device2 and len(candidates) > 2:
            votes_data.append({
                "device_token": device2.token,
                "device_fingerprint_hash": device2.device_fingerprint_hash,
                "candidate_id": candidates[2].id,
                "ip_address": device2.ip_address,
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(minutes=30),
                "is_verified": True,
                "verification_type": "CAPTCHA"
            })
        
        for vote_data in votes_data:
            existing = db.query(Vote).filter(
                Vote.device_token == vote_data["device_token"],
                Vote.candidate_id == vote_data["candidate_id"]
            ).first()
            
            if not existing:
                vote = Vote(
                    id=str(uuid.uuid4()),
                    **vote_data
                )
                db.add(vote)
                candidate = next(c for c in candidates if c.id == vote_data["candidate_id"])
                print(f"Added vote: Device {vote_data['device_token'][:8]}... -> {candidate.last_name}")
        
        db.commit()
        print(f"\n[OK] Votes seeded successfully")
    except Exception as e:
        print(f"Error seeding votes: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    """Main function to seed all test data"""
    print("Initializing database...")
    init_db()
    
    print("\n" + "="*50)
    print("Seeding test data...")
    print("="*50 + "\n")
    
    print("1. Seeding candidates...")
    seed_candidates()
    
    print("\n2. Seeding device tokens...")
    seed_device_tokens()
    
    print("\n3. Seeding votes...")
    seed_votes()
    
    print("\n" + "="*50)
    print("✓ All test data seeded successfully!")
    print("="*50)

if __name__ == "__main__":
    main()


```

```python
"""
Script to seed test data into the database
"""
from app.database import init_db, SessionLocal, Candidate, DeviceToken, Vote
from datetime import datetime, timedelta, timezone
import uuid
import hashlib
import sys

def seed_candidates():
    """Add test candidates to the database"""
    db = SessionLocal()
    try:
        candidates_data = [
            {"first_name": "John", "last_name": "Smith", "normalized_last_name": "smith"},
            {"first_name": "Jane", "last_name": "Doe", "normalized_last_name": "doe"},
            {"first_name": "Michael", "last_name": "Johnson", "normalized_last_name": "johnson"},
            {"first_name": "Sarah", "last_name": "Williams", "normalized_last_name": "williams"},
            {"first_name": "David", "last_name": "Brown", "normalized_last_name": "brown"},
            {"first_name": "Emily", "last_name": "Davis", "normalized_last_name": "davis"},
            {"first_name": "James", "last_name": "Miller", "normalized_last_name": "miller"},
            {"first_name": "Olivia", "last_name": "Wilson", "normalized_last_name": "wilson"},
        ]
        
        for candidate_data in candidates_data:
            existing = db.query(Candidate).filter(
                Candidate.normalized_last_name == candidate_data["normalized_last_name"]
            ).first()
            
            if not existing:
                candidate = Candidate(**candidate_data)
                db.add(candidate)
                print(f"Added candidate: {candidate_data['first_name']} {candidate_data['last_name']}")
        
        db.commit()
        print(f"\n[OK] Candidates seeded successfully")
    except Exception as e:
        print(f"Error seeding candidates: {e}")
        db.rollback()
    finally:
        db.close()

def seed_device_tokens():
    """Add test device tokens to the database"""
    db = SessionLocal()
    try:
        device_data = [
            {
                "device_fingerprint_hash": hashlib.sha256(b"device1").hexdigest(),
                "ip_address": "192.168.1.100",
                "total_votes": 0,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device2").hexdigest(),
                "ip_address": "192.168.1.101",
                "total_votes": 2,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device3").hexdigest(),
                "ip_address": "192.168.1.102",
                "total_votes": 3,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device4_blocked").hexdigest(),
                "ip_address": "192.168.1.103",
                "total_votes": 0,
                "is_blocked": True,
                "block_reason": "Fraud detected"
            }
        ]
        
        for device_info in device_data:
            existing = db.query(DeviceToken).filter(
                DeviceToken.device_fingerprint_hash == device_info["device_fingerprint_hash"]
            ).first()
            
            if not existing:
                token = str(uuid.uuid4())
                device_token = DeviceToken(
                    token=token,
                    device_fingerprint_hash=device_info["device_fingerprint_hash"],
                    ip_address=device_info["ip_address"],
                    first_seen=datetime.now(timezone.utc) - timedelta(days=1),
                    last_seen=datetime.now(timezone.utc),
                    total_votes=device_info["total_votes"],
                    is_blocked=device_info["is_blocked"],
                    block_reason=device_info.get("block_reason")
                )
                db.add(device_token)
                print(f"Added device token: {token[:8]}... (votes: {device_info['total_votes']}, blocked: {device_info['is_blocked']})")
        
        db.commit()
        print(f"\n[OK] Device tokens seeded successfully")
    except Exception as e:
        print(f"Error seeding device tokens: {e}")
        db.rollback()
    finally:
        db.close()

def seed_votes():
    """Add test votes to the database"""
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        device_tokens = db.query(DeviceToken).filter(DeviceToken.is_blocked == False).all()
        
        if not candidates:
            print("No candidates found. Please seed candidates first.")
            return
        
        if not device_tokens:
            print("No device tokens found. Please seed device tokens first.")
            return
        
        votes_data = []
        
        device1 = device_tokens[0] if len(device_tokens) > 0 else None
        device2 = device_tokens[1] if len(device_tokens) > 1 else None
        
        if device1:
            votes_data.append({
                "device_token": device1.token,
                "device_fingerprint_hash": device1.device_fingerprint_hash,
                "candidate_id": candidates[0].id,
                "ip_address": device1.ip_address,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(hours=2),
                "is_verified": False
            })
            
            if len(candidates) > 1:
                votes_data.append({
                    "device_token": device1.token,
                    "device_fingerprint_hash": device1.device_fingerprint_hash,
                    "candidate_id": candidates[1].id,
                    "ip_address": device1.ip_address,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "created_at": datetime.utcnow() - timedelta(hours=1),
                    "is_verified": False
                })
        
        if device2 and len(candidates) > 2:
            votes_data.append({
                "device_token": device2.token,
                "device_fingerprint_hash": device2.device_fingerprint_hash,
                "candidate_id": candidates[2].id,
                "ip_address": device2.ip_address,
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(minutes=30),
                "is_verified": True,
                "verification_type": "CAPTCHA"
            })
        
        for vote_data in votes_data:
            existing = db.query(Vote).filter(
                Vote.device_token == vote_data["device_token"],
                Vote.candidate_id == vote_data["candidate_id"]
            ).first()
            
            if not existing:
                vote = Vote(
                    id=str(uuid.uuid4()),
                    **vote_data
                )
                db.add(vote)
                candidate = next(c for c in candidates if c.id == vote_data["candidate_id"])
                print(f"Added vote: Device {vote_data['device_token'][:8]}... -> {candidate.last_name}")
        
        db.commit()
        print(f"\n[OK] Votes seeded successfully")
    except Exception as e:
        print(f"Error seeding votes: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    """Main function to seed all test data"""
    print("Initializing database...")
    init_db()
    
    print("\n" + "="*50)
    print("Seeding test data...")
    print("="*50 + "\n")
    
    print("1. Seeding candidates...")
    seed_candidates()
    
    print("\n2. Seeding device tokens...")
    seed_device_tokens()
    
    print("\n3. Seeding votes...")
    seed_votes()
    
    print("\n" + "="*50)
    print("✓ All test data seeded successfully!")
    print("="*50)

if __name__ == "__main__":
    main()


```

```python
"""
Script to seed test data into the database
"""
from app.database import init_db, SessionLocal, Candidate, DeviceToken, Vote
from datetime import datetime, timedelta, timezone
import uuid
import hashlib
import sys

def seed_candidates():
    """Add test candidates to the database"""
    db = SessionLocal()
    try:
        candidates_data = [
            {"first_name": "John", "last_name": "Smith", "normalized_last_name": "smith"},
            {"first_name": "Jane", "last_name": "Doe", "normalized_last_name": "doe"},
            {"first_name": "Michael", "last_name": "Johnson", "normalized_last_name": "johnson"},
            {"first_name": "Sarah", "last_name": "Williams", "normalized_last_name": "williams"},
            {"first_name": "David", "last_name": "Brown", "normalized_last_name": "brown"},
            {"first_name": "Emily", "last_name": "Davis", "normalized_last_name": "davis"},
            {"first_name": "James", "last_name": "Miller", "normalized_last_name": "miller"},
            {"first_name": "Olivia", "last_name": "Wilson", "normalized_last_name": "wilson"},
        ]
        
        for candidate_data in candidates_data:
            existing = db.query(Candidate).filter(
                Candidate.normalized_last_name == candidate_data["normalized_last_name"]
            ).first()
            
            if not existing:
                candidate = Candidate(**candidate_data)
                db.add(candidate)
                print(f"Added candidate: {candidate_data['first_name']} {candidate_data['last_name']}")
        
        db.commit()
        print(f"\n[OK] Candidates seeded successfully")
    except Exception as e:
        print(f"Error seeding candidates: {e}")
        db.rollback()
    finally:
        db.close()

def seed_device_tokens():
    """Add test device tokens to the database"""
    db = SessionLocal()
    try:
        device_data = [
            {
                "device_fingerprint_hash": hashlib.sha256(b"device1").hexdigest(),
                "ip_address": "192.168.1.100",
                "total_votes": 0,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device2").hexdigest(),
                "ip_address": "192.168.1.101",
                "total_votes": 2,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device3").hexdigest(),
                "ip_address": "192.168.1.102",
                "total_votes": 3,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device4_blocked").hexdigest(),
                "ip_address": "192.168.1.103",
                "total_votes": 0,
                "is_blocked": True,
                "block_reason": "Fraud detected"
            }
        ]
        
        for device_info in device_data:
            existing = db.query(DeviceToken).filter(
                DeviceToken.device_fingerprint_hash == device_info["device_fingerprint_hash"]
            ).first()
            
            if not existing:
                token = str(uuid.uuid4())
                device_token = DeviceToken(
                    token=token,
                    device_fingerprint_hash=device_info["device_fingerprint_hash"],
                    ip_address=device_info["ip_address"],
                    first_seen=datetime.now(timezone.utc) - timedelta(days=1),
                    last_seen=datetime.now(timezone.utc),
                    total_votes=device_info["total_votes"],
                    is_blocked=device_info["is_blocked"],
                    block_reason=device_info.get("block_reason")
                )
                db.add(device_token)
                print(f"Added device token: {token[:8]}... (votes: {device_info['total_votes']}, blocked: {device_info['is_blocked']})")
        
        db.commit()
        print(f"\n[OK] Device tokens seeded successfully")
    except Exception as e:
        print(f"Error seeding device tokens: {e}")
        db.rollback()
    finally:
        db.close()

def seed_votes():
    """Add test votes to the database"""
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        device_tokens = db.query(DeviceToken).filter(DeviceToken.is_blocked == False).all()
        
        if not candidates:
            print("No candidates found. Please seed candidates first.")
            return
        
        if not device_tokens:
            print("No device tokens found. Please seed device tokens first.")
            return
        
        votes_data = []
        
        device1 = device_tokens[0] if len(device_tokens) > 0 else None
        device2 = device_tokens[1] if len(device_tokens) > 1 else None
        
        if device1:
            votes_data.append({
                "device_token": device1.token,
                "device_fingerprint_hash": device1.device_fingerprint_hash,
                "candidate_id": candidates[0].id,
                "ip_address": device1.ip_address,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "created_at": datetime.now(timezone.utc) - timedelta(hours=2),
                "is_verified": False
            })
            
            if len(candidates) > 1:
                votes_data.append({
                    "device_token": device1.token,
                    "device_fingerprint_hash": device1.device_fingerprint_hash,
                    "candidate_id": candidates[1].id,
                    "ip_address": device1.ip_address,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "created_at": datetime.utcnow() - timedelta(hours=1),
                    "is_verified": False
                })
        
        if device2 and len(candidates) > 2:
            votes_data.append({
                "device_token": device2.token,
                "device_fingerprint_hash": device2.device_fingerprint_hash,
                "candidate_id": candidates[2].id,
                "ip_address": device2.ip_address,
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(minutes=30),
                "is_verified": True,
                "verification_type": "CAPTCHA"
            })
        
        for vote_data in votes_data:
            existing = db.query(Vote).filter(
                Vote.device_token == vote_data["device_token"],
                Vote.candidate_id == vote_data["candidate_id"]
            ).first()
            
            if not existing:
                vote = Vote(
                    id=str(uuid.uuid4()),
                    **vote_data
                )
                db.add(vote)
                candidate = next(c for c in candidates if c.id == vote_data["candidate_id"])
                print(f"Added vote: Device {vote_data['device_token'][:8]}... -> {candidate.last_name}")
        
        db.commit()
        print(f"\n[OK] Votes seeded successfully")
    except Exception as e:
        print(f"Error seeding votes: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    """Main function to seed all test data"""
    print("Initializing database...")
    init_db()
    
    print("\n" + "="*50)
    print("Seeding test data...")
    print("="*50 + "\n")
    
    print("1. Seeding candidates...")
    seed_candidates()
    
    print("\n2. Seeding device tokens...")
    seed_device_tokens()
    
    print("\n3. Seeding votes...")
    seed_votes()
    
    print("\n" + "="*50)
    print("✓ All test data seeded successfully!")
    print("="*50)

if __name__ == "__main__":
    main()


```

```python
"""
Script to seed test data into the database
"""
from app.database import init_db, SessionLocal, Candidate, DeviceToken, Vote
from datetime import datetime, timedelta, timezone
import uuid
import hashlib
import sys

def seed_candidates():
    """Add test candidates to the database"""
    db = SessionLocal()
    try:
        candidates_data = [
            {"first_name": "John", "last_name": "Smith", "normalized_last_name": "smith"},
            {"first_name": "Jane", "last_name": "Doe", "normalized_last_name": "doe"},
            {"first_name": "Michael", "last_name": "Johnson", "normalized_last_name": "johnson"},
            {"first_name": "Sarah", "last_name": "Williams", "normalized_last_name": "williams"},
            {"first_name": "David", "last_name": "Brown", "normalized_last_name": "brown"},
            {"first_name": "Emily", "last_name": "Davis", "normalized_last_name": "davis"},
            {"first_name": "James", "last_name": "Miller", "normalized_last_name": "miller"},
            {"first_name": "Olivia", "last_name": "Wilson", "normalized_last_name": "wilson"},
        ]
        
        for candidate_data in candidates_data:
            existing = db.query(Candidate).filter(
                Candidate.normalized_last_name == candidate_data["normalized_last_name"]
            ).first()
            
            if not existing:
                candidate = Candidate(**candidate_data)
                db.add(candidate)
                print(f"Added candidate: {candidate_data['first_name']} {candidate_data['last_name']}")
        
        db.commit()
        print(f"\n[OK] Candidates seeded successfully")
    except Exception as e:
        print(f"Error seeding candidates: {e}")
        db.rollback()
    finally:
        db.close()

def seed_device_tokens():
    """Add test device tokens to the database"""
    db = SessionLocal()
    try:
        device_data = [
            {
                "device_fingerprint_hash": hashlib.sha256(b"device1").hexdigest(),
                "ip_address": "192.168.1.100",
                "total_votes": 0,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device2").hexdigest(),
                "ip_address": "192.168.1.101",
                "total_votes": 2,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device3").hexdigest(),
                "ip_address": "192.168.1.102",
                "total_votes": 3,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device4_blocked").hexdigest(),
                "ip_address": "192.168.1.103",
                "total_votes": 0,
                "is_blocked": True,
                "block_reason": "Fraud detected"
            }
        ]
        
        for device_info in device_data:
            existing = db.query(DeviceToken).filter(
                DeviceToken.device_fingerprint_hash == device_info["device_fingerprint_hash"]
            ).first()
            
            if not existing:
                token = str(uuid.uuid4())
                device_token = DeviceToken(
                    token=token,
                    device_fingerprint_hash=device_info["device_fingerprint_hash"],
                    ip_address=device_info["ip_address"],
                    first_seen=datetime.now(timezone.utc) - timedelta(days=1),
                    last_seen=datetime.now(timezone.utc),
                    total_votes=device_info["total_votes"],
                    is_blocked=device_info["is_blocked"],
                    block_reason=device_info.get("block_reason")
                )
                db.add(device_token)
                print(f"Added device token: {token[:8]}... (votes: {device_info['total_votes']}, blocked: {device_info['is_blocked']})")
        
        db.commit()
        print(f"\n[OK] Device tokens seeded successfully")
    except Exception as e:
        print(f"Error seeding device tokens: {e}")
        db.rollback()
    finally:
        db.close()

def seed_votes():
    """Add test votes to the database"""
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        device_tokens = db.query(DeviceToken).filter(DeviceToken.is_blocked == False).all()
        
        if not candidates:
            print("No candidates found. Please seed candidates first.")
            return
        
        if not device_tokens:
            print("No device tokens found. Please seed device tokens first.")
            return
        
        votes_data = []
        
        device1 = device_tokens[0] if len(device_tokens) > 0 else None
        device2 = device_tokens[1] if len(device_tokens) > 1 else None
        
        if device1:
            votes_data.append({
                "device_token": device1.token,
                "device_fingerprint_hash": device1.device_fingerprint_hash,
                "candidate_id": candidates[0].id,
                "ip_address": device1.ip_address,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "created_at": datetime.now(timezone.utc) - timedelta(hours=2),
                "is_verified": False
            })
            
            if len(candidates) > 1:
                votes_data.append({
                    "device_token": device1.token,
                    "device_fingerprint_hash": device1.device_fingerprint_hash,
                    "candidate_id": candidates[1].id,
                    "ip_address": device1.ip_address,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "created_at": datetime.now(timezone.utc) - timedelta(hours=1),
                    "is_verified": False
                })
        
        if device2 and len(candidates) > 2:
            votes_data.append({
                "device_token": device2.token,
                "device_fingerprint_hash": device2.device_fingerprint_hash,
                "candidate_id": candidates[2].id,
                "ip_address": device2.ip_address,
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "created_at": datetime.utcnow() - timedelta(minutes=30),
                "is_verified": True,
                "verification_type": "CAPTCHA"
            })
        
        for vote_data in votes_data:
            existing = db.query(Vote).filter(
                Vote.device_token == vote_data["device_token"],
                Vote.candidate_id == vote_data["candidate_id"]
            ).first()
            
            if not existing:
                vote = Vote(
                    id=str(uuid.uuid4()),
                    **vote_data
                )
                db.add(vote)
                candidate = next(c for c in candidates if c.id == vote_data["candidate_id"])
                print(f"Added vote: Device {vote_data['device_token'][:8]}... -> {candidate.last_name}")
        
        db.commit()
        print(f"\n[OK] Votes seeded successfully")
    except Exception as e:
        print(f"Error seeding votes: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    """Main function to seed all test data"""
    print("Initializing database...")
    init_db()
    
    print("\n" + "="*50)
    print("Seeding test data...")
    print("="*50 + "\n")
    
    print("1. Seeding candidates...")
    seed_candidates()
    
    print("\n2. Seeding device tokens...")
    seed_device_tokens()
    
    print("\n3. Seeding votes...")
    seed_votes()
    
    print("\n" + "="*50)
    print("✓ All test data seeded successfully!")
    print("="*50)

if __name__ == "__main__":
    main()


```

```python
"""
Script to seed test data into the database
"""
from app.database import init_db, SessionLocal, Candidate, DeviceToken, Vote
from datetime import datetime, timedelta, timezone
import uuid
import hashlib
import sys

def seed_candidates():
    """Add test candidates to the database"""
    db = SessionLocal()
    try:
        candidates_data = [
            {"first_name": "John", "last_name": "Smith", "normalized_last_name": "smith"},
            {"first_name": "Jane", "last_name": "Doe", "normalized_last_name": "doe"},
            {"first_name": "Michael", "last_name": "Johnson", "normalized_last_name": "johnson"},
            {"first_name": "Sarah", "last_name": "Williams", "normalized_last_name": "williams"},
            {"first_name": "David", "last_name": "Brown", "normalized_last_name": "brown"},
            {"first_name": "Emily", "last_name": "Davis", "normalized_last_name": "davis"},
            {"first_name": "James", "last_name": "Miller", "normalized_last_name": "miller"},
            {"first_name": "Olivia", "last_name": "Wilson", "normalized_last_name": "wilson"},
        ]
        
        for candidate_data in candidates_data:
            existing = db.query(Candidate).filter(
                Candidate.normalized_last_name == candidate_data["normalized_last_name"]
            ).first()
            
            if not existing:
                candidate = Candidate(**candidate_data)
                db.add(candidate)
                print(f"Added candidate: {candidate_data['first_name']} {candidate_data['last_name']}")
        
        db.commit()
        print(f"\n[OK] Candidates seeded successfully")
    except Exception as e:
        print(f"Error seeding candidates: {e}")
        db.rollback()
    finally:
        db.close()

def seed_device_tokens():
    """Add test device tokens to the database"""
    db = SessionLocal()
    try:
        device_data = [
            {
                "device_fingerprint_hash": hashlib.sha256(b"device1").hexdigest(),
                "ip_address": "192.168.1.100",
                "total_votes": 0,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device2").hexdigest(),
                "ip_address": "192.168.1.101",
                "total_votes": 2,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device3").hexdigest(),
                "ip_address": "192.168.1.102",
                "total_votes": 3,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device4_blocked").hexdigest(),
                "ip_address": "192.168.1.103",
                "total_votes": 0,
                "is_blocked": True,
                "block_reason": "Fraud detected"
            }
        ]
        
        for device_info in device_data:
            existing = db.query(DeviceToken).filter(
                DeviceToken.device_fingerprint_hash == device_info["device_fingerprint_hash"]
            ).first()
            
            if not existing:
                token = str(uuid.uuid4())
                device_token = DeviceToken(
                    token=token,
                    device_fingerprint_hash=device_info["device_fingerprint_hash"],
                    ip_address=device_info["ip_address"],
                    first_seen=datetime.now(timezone.utc) - timedelta(days=1),
                    last_seen=datetime.now(timezone.utc),
                    total_votes=device_info["total_votes"],
                    is_blocked=device_info["is_blocked"],
                    block_reason=device_info.get("block_reason")
                )
                db.add(device_token)
                print(f"Added device token: {token[:8]}... (votes: {device_info['total_votes']}, blocked: {device_info['is_blocked']})")
        
        db.commit()
        print(f"\n[OK] Device tokens seeded successfully")
    except Exception as e:
        print(f"Error seeding device tokens: {e}")
        db.rollback()
    finally:
        db.close()

def seed_votes():
    """Add test votes to the database"""
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        device_tokens = db.query(DeviceToken).filter(DeviceToken.is_blocked == False).all()
        
        if not candidates:
            print("No candidates found. Please seed candidates first.")
            return
        
        if not device_tokens:
            print("No device tokens found. Please seed device tokens first.")
            return
        
        votes_data = []
        
        device1 = device_tokens[0] if len(device_tokens) > 0 else None
        device2 = device_tokens[1] if len(device_tokens) > 1 else None
        
        if device1:
            votes_data.append({
                "device_token": device1.token,
                "device_fingerprint_hash": device1.device_fingerprint_hash,
                "candidate_id": candidates[0].id,
                "ip_address": device1.ip_address,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "created_at": datetime.now(timezone.utc) - timedelta(hours=2),
                "is_verified": False
            })
            
            if len(candidates) > 1:
                votes_data.append({
                    "device_token": device1.token,
                    "device_fingerprint_hash": device1.device_fingerprint_hash,
                    "candidate_id": candidates[1].id,
                    "ip_address": device1.ip_address,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "created_at": datetime.now(timezone.utc) - timedelta(hours=1),
                    "is_verified": False
                })
        
        if device2 and len(candidates) > 2:
            votes_data.append({
                "device_token": device2.token,
                "device_fingerprint_hash": device2.device_fingerprint_hash,
                "candidate_id": candidates[2].id,
                "ip_address": device2.ip_address,
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "created_at": datetime.now(timezone.utc) - timedelta(minutes=30),
                "is_verified": True,
                "verification_type": "CAPTCHA"
            })
        
        for vote_data in votes_data:
            existing = db.query(Vote).filter(
                Vote.device_token == vote_data["device_token"],
                Vote.candidate_id == vote_data["candidate_id"]
            ).first()
            
            if not existing:
                vote = Vote(
                    id=str(uuid.uuid4()),
                    **vote_data
                )
                db.add(vote)
                candidate = next(c for c in candidates if c.id == vote_data["candidate_id"])
                print(f"Added vote: Device {vote_data['device_token'][:8]}... -> {candidate.last_name}")
        
        db.commit()
        print(f"\n[OK] Votes seeded successfully")
    except Exception as e:
        print(f"Error seeding votes: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    """Main function to seed all test data"""
    print("Initializing database...")
    init_db()
    
    print("\n" + "="*50)
    print("Seeding test data...")
    print("="*50 + "\n")
    
    print("1. Seeding candidates...")
    seed_candidates()
    
    print("\n2. Seeding device tokens...")
    seed_device_tokens()
    
    print("\n3. Seeding votes...")
    seed_votes()
    
    print("\n" + "="*50)
    print("✓ All test data seeded successfully!")
    print("="*50)

if __name__ == "__main__":
    main()


```

```python
"""
Script to seed test data into the database
"""
from app.database import init_db, SessionLocal, Candidate, DeviceToken, Vote
from datetime import datetime, timedelta, timezone
import uuid
import hashlib
import sys

def seed_candidates():
    """Add test candidates to the database"""
    db = SessionLocal()
    try:
        candidates_data = [
            {"first_name": "John", "last_name": "Smith", "normalized_last_name": "smith"},
            {"first_name": "Jane", "last_name": "Doe", "normalized_last_name": "doe"},
            {"first_name": "Michael", "last_name": "Johnson", "normalized_last_name": "johnson"},
            {"first_name": "Sarah", "last_name": "Williams", "normalized_last_name": "williams"},
            {"first_name": "David", "last_name": "Brown", "normalized_last_name": "brown"},
            {"first_name": "Emily", "last_name": "Davis", "normalized_last_name": "davis"},
            {"first_name": "James", "last_name": "Miller", "normalized_last_name": "miller"},
            {"first_name": "Olivia", "last_name": "Wilson", "normalized_last_name": "wilson"},
        ]
        
        for candidate_data in candidates_data:
            existing = db.query(Candidate).filter(
                Candidate.normalized_last_name == candidate_data["normalized_last_name"]
            ).first()
            
            if not existing:
                candidate = Candidate(**candidate_data)
                db.add(candidate)
                print(f"Added candidate: {candidate_data['first_name']} {candidate_data['last_name']}")
        
        db.commit()
        print(f"\n[OK] Candidates seeded successfully")
    except Exception as e:
        print(f"Error seeding candidates: {e}")
        db.rollback()
    finally:
        db.close()

def seed_device_tokens():
    """Add test device tokens to the database"""
    db = SessionLocal()
    try:
        device_data = [
            {
                "device_fingerprint_hash": hashlib.sha256(b"device1").hexdigest(),
                "ip_address": "192.168.1.100",
                "total_votes": 0,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device2").hexdigest(),
                "ip_address": "192.168.1.101",
                "total_votes": 2,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device3").hexdigest(),
                "ip_address": "192.168.1.102",
                "total_votes": 3,
                "is_blocked": False
            },
            {
                "device_fingerprint_hash": hashlib.sha256(b"device4_blocked").hexdigest(),
                "ip_address": "192.168.1.103",
                "total_votes": 0,
                "is_blocked": True,
                "block_reason": "Fraud detected"
            }
        ]
        
        for device_info in device_data:
            existing = db.query(DeviceToken).filter(
                DeviceToken.device_fingerprint_hash == device_info["device_fingerprint_hash"]
            ).first()
            
            if not existing:
                token = str(uuid.uuid4())
                device_token = DeviceToken(
                    token=token,
                    device_fingerprint_hash=device_info["device_fingerprint_hash"],
                    ip_address=device_info["ip_address"],
                    first_seen=datetime.now(timezone.utc) - timedelta(days=1),
                    last_seen=datetime.now(timezone.utc),
                    total_votes=device_info["total_votes"],
                    is_blocked=device_info["is_blocked"],
                    block_reason=device_info.get("block_reason")
                )
                db.add(device_token)
                print(f"Added device token: {token[:8]}... (votes: {device_info['total_votes']}, blocked: {device_info['is_blocked']})")
        
        db.commit()
        print(f"\n[OK] Device tokens seeded successfully")
    except Exception as e:
        print(f"Error seeding device tokens: {e}")
        db.rollback()
    finally:
        db.close()

def seed_votes():
    """Add test votes to the database"""
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        device_tokens = db.query(DeviceToken).filter(DeviceToken.is_blocked == False).all()
        
        if not candidates:
            print("No candidates found. Please seed candidates first.")
            return
        
        if not device_tokens:
            print("No device tokens found. Please seed device tokens first.")
            return
        
        votes_data = []
        
        device1 = device_tokens[0] if len(device_tokens) > 0 else None
        device2 = device_tokens[1] if len(device_tokens) > 1 else None
        
        if device1:
            votes_data.append({
                "device_token": device1.token,
                "device_fingerprint_hash": device1.device_fingerprint_hash,
                "candidate_id": candidates[0].id,
                "ip_address": device1.ip_address,
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "created_at": datetime.now(timezone.utc) - timedelta(hours=2),
                "is_verified": False
            })
            
            if len(candidates) > 1:
                votes_data.append({
                    "device_token": device1.token,
                    "device_fingerprint_hash": device1.device_fingerprint_hash,
                    "candidate_id": candidates[1].id,
                    "ip_address": device1.ip_address,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "created_at": datetime.now(timezone.utc) - timedelta(hours=1),
                    "is_verified": False
                })
        
        if device2 and len(candidates) > 2:
            votes_data.append({
                "device_token": device2.token,
                "device_fingerprint_hash": device2.device_fingerprint_hash,
                "candidate_id": candidates[2].id,
                "ip_address": device2.ip_address,
                "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "created_at": datetime.now(timezone.utc) - timedelta(minutes=30),
                "is_verified": True,
                "verification_type": "CAPTCHA"
            })
        
        for vote_data in votes_data:
            existing = db.query(Vote).filter(
                Vote.device_token == vote_data["device_token"],
                Vote.candidate_id == vote_data["candidate_id"]
            ).first()
            
            if not existing:
                vote = Vote(
                    id=str(uuid.uuid4()),
                    **vote_data
                )
                db.add(vote)
                candidate = next(c for c in candidates if c.id == vote_data["candidate_id"])
                print(f"Added vote: Device {vote_data['device_token'][:8]}... -> {candidate.last_name}")
        
        db.commit()
        print(f"\n[OK] Votes seeded successfully")
    except Exception as e:
        print(f"Error seeding votes: {e}")
        db.rollback()
    finally:
        db.close()

def main():
    """Main function to seed all test data"""
    print("Initializing database...")
    init_db()
    
    print("\n" + "="*50)
    print("Seeding test data...")
    print("="*50 + "\n")
    
    print("1. Seeding candidates...")
    seed_candidates()
    
    print("\n2. Seeding device tokens...")
    seed_device_tokens()
    
    print("\n3. Seeding votes...")
    seed_votes()
    
    print("\n" + "="*50)
    print("[OK] All test data seeded successfully!")
    print("="*50)

if __name__ == "__main__":
    main()


```


Created a seeding script and fixed encoding and deprecation warnings. The script ran successfully and seeded test data.

## Created `backend/seed_data.py`

This script adds test data:

### 1. **Candidates** (8 total)
- Adds 4 additional candidates beyond the initial 4:
  - David Brown
  - Emily Davis
  - James Miller
  - Olivia Wilson

### 2. **Device Tokens** (4 devices)
- Device 1: 0 votes, not blocked
- Device 2: 2 votes, not blocked
- Device 3: 3 votes (max), not blocked
- Device 4: 0 votes, blocked (for testing blocked device scenarios)

### 3. **Votes** (3 test votes)
- Device 1 → Smith (2 hours ago)
- Device 1 → Doe (1 hour ago)
- Device 2 → Johnson (30 minutes ago, verified with CAPTCHA)

## Usage

Run from the `backend` directory:

```bash
cd backend
python seed_data.py
```

The script:
- Initializes the database if needed
- Checks for existing data (won't duplicate)
- Seeds candidates, device tokens, and votes
- Provides clear success messages

This data supports testing:
- Vote limits (device with 3 votes)
- Blocked devices
- Verified votes
- Multiple votes from the same device
- Different candidates

You can run the script multiple times; it only adds new data that doesn't already exist.

```shellscript
cd backend
python seed_data.py
```

