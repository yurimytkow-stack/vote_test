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

