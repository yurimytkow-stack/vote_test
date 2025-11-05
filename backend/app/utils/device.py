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

