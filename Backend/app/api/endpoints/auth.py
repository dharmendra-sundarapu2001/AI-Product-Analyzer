from fastapi import APIRouter, HTTPException, Depends, status, Form
from fastapi.security import HTTPBearer
from pydantic import BaseModel, EmailStr
import logging
from datetime import datetime, timedelta
from typing import Optional
import json
import jwt
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import User
from app.core.config import settings
from app.core.security import hash_password, verify_password, generate_verification_token, get_current_user, create_access_token

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()
security = HTTPBearer()

class GoogleAuthRequest(BaseModel):
    credential: str
    user_info: dict

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str
    confirm_password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class LoginResponse(BaseModel):
    success: bool
    message: str
    user: Optional[dict] = None
    access_token: Optional[str] = None

def decode_google_token(token: str) -> dict:
    """Decode Google JWT token"""
    try:
        # Split the token and decode the payload
        payload = token.split('.')[1]
        # Add padding if needed
        payload += '=' * (4 - len(payload) % 4)
        decoded_bytes = jwt.utils.base64url_decode(payload)
        return json.loads(decoded_bytes.decode('utf-8'))
    except Exception as e:
        logger.error(f"❌ Failed to decode Google token: {e}")
        raise HTTPException(status_code=400, detail="Invalid Google token")

@router.post("/register", response_model=LoginResponse)
async def register(register_request: RegisterRequest, db: Session = Depends(get_db)):
    """
    Register a new user with email and password
    """
    try:
        logger.info(f"📝 User registration attempt initiated at {datetime.now()}")
        logger.info(f"👤 Registration attempt for email: {register_request.email}")
        
        # Validate password confirmation
        if register_request.password != register_request.confirm_password:
            logger.warning(f"❌ Password confirmation mismatch for {register_request.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwords do not match"
            )
        
        # Check if user already exists
        existing_user = db.query(User).filter(User.email == register_request.email).first()
        if existing_user:
            logger.warning(f"❌ Registration failed: User already exists for {register_request.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            )
        
        # Hash password
        hashed_password = hash_password(register_request.password)
        
        # Create new user
        new_user = User(
            email=register_request.email,
            name=register_request.name,
            hashed_password=hashed_password,
            auth_method="email",
            is_active=True,
            is_verified=False  # Email verification required
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        logger.info(f"✅ New user registered successfully: {register_request.email}")
        
        # Create JWT access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": str(new_user.id), "email": new_user.email},
            expires_delta=access_token_expires
        )
        
        logger.info(f"🎫 JWT token generated for new user {register_request.email}")
        logger.info(f"📝 Registration completed successfully at {datetime.now()}")
        
        return LoginResponse(
            success=True,
            message="Registration successful",
            user={
                "id": new_user.id,
                "email": new_user.email,
                "name": new_user.name,
                "auth_method": new_user.auth_method,
                "is_verified": new_user.is_verified
            },
            access_token=access_token
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Registration error: {str(e)}")
        logger.error(f"📝 Registration failed at {datetime.now()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
        )

@router.post("/login", response_model=LoginResponse)
async def login(login_request: LoginRequest, db: Session = Depends(get_db)):
    """
    Login with email and password
    """
    try:
        logger.info(f"🔐 Traditional login attempt initiated at {datetime.now()}")
        logger.info(f"👤 Login attempt for email: {login_request.email}")
        
        # Find user by email
        user = db.query(User).filter(User.email == login_request.email).first()
        if not user:
            logger.warning(f"❌ Login failed: User not found for {login_request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Check if user has traditional auth method
        if user.auth_method not in ["email", "both"] or not user.hashed_password:
            logger.warning(f"❌ Login failed: No password auth for {login_request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Please use Google Sign-In for this account"
            )
        
        # Verify password
        if not verify_password(login_request.password, user.hashed_password):
            logger.warning(f"❌ Login failed: Invalid password for {login_request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.commit()
        db.refresh(user)
        
        logger.info(f"✅ Traditional login successful for: {login_request.email}")
        
        # Create JWT access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": str(user.id), "email": user.email},
            expires_delta=access_token_expires
        )
        
        logger.info(f"🎫 JWT token generated for user {login_request.email}")
        logger.info(f"🔐 Login completed successfully at {datetime.now()}")
        
        return LoginResponse(
            success=True,
            message="Login successful",
            user={
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "auth_method": user.auth_method,
                "is_verified": user.is_verified,
                "picture": user.picture
            },
            access_token=access_token
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Login error: {str(e)}")
        logger.error(f"🔐 Login failed at {datetime.now()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )

@router.post("/google-login", response_model=LoginResponse)
async def google_login(auth_request: GoogleAuthRequest, db: Session = Depends(get_db)):
    """
    Handle Google OAuth login and persist user in database
    """
    try:
        logger.info(f"🔐 Google OAuth login attempt initiated at {datetime.now()}")
        
        # Extract user information
        user_info = auth_request.user_info
        google_id = user_info.get('sub')
        user_email = user_info.get('email')
        user_name = user_info.get('name', '')
        given_name = user_info.get('given_name', '')
        family_name = user_info.get('family_name', '')
        picture = user_info.get('picture', '')
        
        if not user_email or not google_id:
            logger.error("❌ Authentication failed: Missing email or Google ID")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email and Google ID are required for authentication"
            )
        
        logger.info(f"👤 Processing authentication for: {user_email}")
        
        # Check if user exists in database
        existing_user = db.query(User).filter(
            (User.google_id == google_id) | (User.email == user_email)
        ).first()
        
        if existing_user:
            # Update existing user for Google OAuth
            existing_user.last_login = datetime.utcnow()
            existing_user.name = user_name
            existing_user.given_name = given_name
            existing_user.family_name = family_name
            existing_user.picture = picture
            existing_user.is_active = True
            
            # Update auth method if not already set
            if existing_user.auth_method == "email" and existing_user.google_id is None:
                existing_user.google_id = google_id
                existing_user.auth_method = "both"
            elif existing_user.google_id is None:
                existing_user.google_id = google_id
                existing_user.auth_method = "google"
            
            db.commit()
            db.refresh(existing_user)
            
            logger.info(f"✅ Existing user logged in via Google: {user_email}")
            user_record = existing_user
        else:
            # Create new user with Google OAuth
            new_user = User(
                google_id=google_id,
                email=user_email,
                name=user_name,
                given_name=given_name,
                family_name=family_name,
                picture=picture,
                auth_method="google",
                is_active=True,
                is_verified=True  # Google accounts are pre-verified
            )
            db.add(new_user)
            db.commit()
            db.refresh(new_user)
            
            logger.info(f"✅ New user created via Google OAuth: {user_email}")
            user_record = new_user
        
        # Create JWT access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": str(user_record.id), "email": user_record.email},
            expires_delta=access_token_expires
        )
        
        logger.info(f"🎫 JWT token generated for user {user_email}")
        logger.info(f"🕐 Login completed successfully at {datetime.now()}")
        
        return LoginResponse(
            success=True,
            message="Login successful",
            user={
                "id": user_record.id,
                "google_id": user_record.google_id,
                "email": user_record.email,
                "name": user_record.name,
                "given_name": user_record.given_name,
                "family_name": user_record.family_name,
                "picture": user_record.picture,
                "auth_method": user_record.auth_method,
                "is_verified": user_record.is_verified
            },
            access_token=access_token
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Authentication error: {str(e)}")
        logger.error(f"🕐 Login failed at {datetime.now()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Authentication failed: {str(e)}"
        )


@router.get("/test", response_model=dict)
async def test_auth(current_user: User = Depends(get_current_user)):
    """Test endpoint to verify authentication is working"""
    return {
        "success": True,
        "message": "Authentication working",
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name
        },
        "timestamp": datetime.now().isoformat()
    }


@router.post("/logout")
async def logout():
    """
    Handle user logout
    """
    logger.info(f"🚪 User logout initiated at {datetime.now()}")
    logger.info(f"✅ Logout completed successfully at {datetime.now()}")
    
    return {"success": True, "message": "Logout successful"}

@router.get("/verify-token")
async def verify_token(token: str = Depends(security)):
    """
    Verify access token
    """
    try:
        logger.info(f"🔍 Token verification initiated at {datetime.now()}")
        
        # Simple token validation for demo
        if token.credentials.startswith("demo_token_"):
            logger.info(f"✅ Token verification successful at {datetime.now()}")
            return {"valid": True, "message": "Token is valid"}
        else:
            logger.warning(f"⚠️ Invalid token format at {datetime.now()}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Token verification error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token verification failed"
        )
