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

