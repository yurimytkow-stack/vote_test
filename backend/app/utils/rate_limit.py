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

