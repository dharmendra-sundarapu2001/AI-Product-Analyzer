"""
Security utilities for password hashing and token management
"""
import bcrypt
import secrets
from typing import Optional
from datetime import datetime, timedelta
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User
from app.core.config import settings

# OAuth2 scheme for bearer token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def debug_oauth2_scheme(request):
    """Debug function to check what OAuth2PasswordBearer receives"""
    authorization: str = request.headers.get("Authorization")
    print(f"🔍 DEBUG OAuth2: Authorization header: {authorization}")
    if authorization:
        scheme, _, token = authorization.partition(" ")
        print(f"🔍 DEBUG OAuth2: Scheme: {scheme}, Token: {token[:50] if token else 'None'}...")
    else:
        print("🔍 DEBUG OAuth2: No Authorization header found")
    return authorization

# JWT token configuration
SECRET_KEY = settings.SECRET_KEY if hasattr(settings, 'SECRET_KEY') else "your-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
        print(f"🔍 DEBUG: Using provided expires_delta: {expires_delta}")
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        print(f"🔍 DEBUG: Using ACCESS_TOKEN_EXPIRE_MINUTES: {ACCESS_TOKEN_EXPIRE_MINUTES} minutes")
    
    print(f"🔍 DEBUG: Token will expire at: {expire}")
    to_encode.update({"exp": expire})
    
    print(f"🔍 DEBUG: Creating JWT with data: {to_encode}")
    print(f"🔍 DEBUG: Using SECRET_KEY: {SECRET_KEY[:10]}...")
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    print(f"🔍 DEBUG: Created JWT token: {encoded_jwt[:50]}...")
    return encoded_jwt


def verify_token(token: str, credentials_exception):
    try:
        print(f"🔍 DEBUG: Verifying token with SECRET_KEY: {SECRET_KEY[:10]}...")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        print(f"🔍 DEBUG: Token payload: {payload}")
        
        user_id: str = payload.get("sub")
        print(f"🔍 DEBUG: Extracted user_id from token: {user_id}")
        
        if user_id is None:
            print("🔍 DEBUG: No 'sub' field in token")
            raise credentials_exception
            
        # Check token expiration
        exp = payload.get("exp")
        if exp:
            from datetime import datetime
            exp_time = datetime.fromtimestamp(exp)
            current_time = datetime.now()
            print(f"🔍 DEBUG: Token expires at: {exp_time}")
            print(f"🔍 DEBUG: Current time: {current_time}")
            print(f"🔍 DEBUG: Token valid: {exp_time > current_time}")
        
        return user_id
    except JWTError as e:
        print(f"🔍 DEBUG: JWT decode error: {e}")
        raise credentials_exception
    except Exception as e:
        print(f"🔍 DEBUG: Unexpected error in verify_token: {e}")
        raise credentials_exception


async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        print(f"🔍 DEBUG: Received token: {token[:50]}..." if token else "🔍 DEBUG: No token received")
        user_id = verify_token(token, credentials_exception)
        print(f"🔍 DEBUG: Extracted user_id: {user_id}")
        
        user = db.query(User).filter(User.id == int(user_id)).first()
        print(f"🔍 DEBUG: Found user: {user.email if user else 'None'}")
        
        if user is None:
            print("🔍 DEBUG: User not found in database")
            raise credentials_exception
            
        print(f"🔍 DEBUG: Authentication successful for user: {user.email}")
        return user
    except ValueError as e:
        print(f"🔍 DEBUG: ValueError in get_current_user: {e}")
        raise credentials_exception
    except Exception as e:
        print(f"🔍 DEBUG: Exception in get_current_user: {e}")
        raise credentials_exception


def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')

def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    password_bytes = password.encode('utf-8')
    hashed_bytes = hashed_password.encode('utf-8')
    return bcrypt.checkpw(password_bytes, hashed_bytes)

def generate_verification_token() -> str:
    """Generate a secure random token for email verification"""
    return secrets.token_urlsafe(32)
