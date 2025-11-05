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

