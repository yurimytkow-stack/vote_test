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

