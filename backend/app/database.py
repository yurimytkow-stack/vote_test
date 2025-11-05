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

