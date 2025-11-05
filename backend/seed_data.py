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

