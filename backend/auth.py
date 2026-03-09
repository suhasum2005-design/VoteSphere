"""
VoteSphere Authentication Module
Handles password hashing, OTP generation, and verification
"""

import bcrypt
import random
import string
import hashlib
from datetime import datetime, timedelta
from backend.database import execute_query

# In-memory OTP store (in production use Redis/DB)
_otp_store = {}


def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def check_password(password: str, hashed: str) -> bool:
    """Verify a password against its hash"""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False


def generate_otp(length=6) -> str:
    """Generate a numeric OTP"""
    return ''.join(random.choices(string.digits, k=length))


def store_otp(mobile: str, otp: str, ttl_minutes=10):
    """Store OTP with expiry"""
    _otp_store[mobile] = {
        'otp': otp,
        'expires': datetime.utcnow() + timedelta(minutes=ttl_minutes)
    }


def verify_otp(mobile: str, otp: str) -> bool:
    """Verify OTP for a mobile number"""
    if mobile not in _otp_store:
        return False
    entry = _otp_store[mobile]
    if datetime.utcnow() > entry['expires']:
        del _otp_store[mobile]
        return False
    if entry['otp'] == otp:
        del _otp_store[mobile]
        return True
    return False


def hash_voter_identity(voter_id: str, aadhaar: str) -> str:
    """Create an anonymized hash of voter identity"""
    combined = f"{voter_id}:{aadhaar}"
    return hashlib.sha256(combined.encode()).hexdigest()


def validate_aadhaar(aadhaar: str) -> bool:
    """Validate Aadhaar number format (12 digits)"""
    return aadhaar.isdigit() and len(aadhaar) == 12


def validate_voter_id(voter_id: str) -> bool:
    """Validate basic voter ID format"""
    return len(voter_id) >= 5 and voter_id.isalnum()


def log_login_attempt(email: str, ip: str, success: bool):
    """Log each login attempt to database"""
    execute_query(
        "INSERT INTO login_attempts (email, ip_address, success) VALUES (?, ?, ?)",
        (email, ip, 1 if success else 0),
        commit=True
    )
