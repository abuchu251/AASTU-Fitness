"""API endpoints for authentication service."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from loguru import logger

from .db import get_session
from .models import User
from .auth import verify_password, get_password_hash, create_access_token, get_user_from_token

router = APIRouter()
security = HTTPBearer()


# Request/Response Models
class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None
    role: str = "employee"  # Default to employee
    department: Optional[str] = None


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserUpdateRequest(BaseModel):
    name: Optional[str] = None
    department: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    role: str
    email: str


class UserResponse(BaseModel):
    user_id: str
    email: str
    name: Optional[str]
    role: str
    department: Optional[str]
    is_active: bool
    created_at: str

    class Config:
        from_attributes = True


class PublicUserResponse(BaseModel):
    """Public user information (no sensitive data)."""
    user_id: str
    name: Optional[str] = None
    email: str


# Dependency to get current user from token
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_session)
) -> User:
    """
    Dependency to get current authenticated user from JWT token.
    
    Raises:
        HTTPException: If token is invalid or user not found
    """
    token = credentials.credentials
    user_data = get_user_from_token(token)
    
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = user_data.get("user_id")
    result = await session.execute(select(User).where(User.user_id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    return user


# Dependency to require HR admin role
async def require_hr_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency to require HR admin or super admin role.
    
    Raises:
        HTTPException: If user is not HR admin or super admin
    """
    if current_user.role not in ["hr_admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="HR admin access required"
        )
    return current_user


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="""
    Register a new user account in the system.
    
    **Features:**
    - Validates email format and uniqueness
    - Hashes password securely using bcrypt
    - Creates user account with default role 'employee'
    - Returns user information with JWT token
    
    **Roles:**
    - `employee`: Regular user (default)
    - `hr_admin`: HR administrator
    - `super_admin`: System administrator
    """,
    responses={
        201: {
            "description": "User successfully registered",
            "content": {
                "application/json": {
                    "example": {
                        "user_id": "123e4567-e89b-12d3-a456-426614174000",
                        "email": "user@example.com",
                        "name": "John Doe",
                        "role": "employee",
                        "department": "Engineering",
                        "is_active": True,
                        "created_at": "2024-01-01T00:00:00Z"
                    }
                }
            }
        },
        400: {"description": "Email already registered or invalid role"},
        500: {"description": "Internal server error"}
    }
)
async def register(
    register_request: UserRegisterRequest,
    session: AsyncSession = Depends(get_session)
):
    """
    Register a new user account.
    
    Args:
        register_request: User registration data (email, password, name, role, department)
        session: Database session
        
    Returns:
        UserResponse: Created user information
        
    Raises:
        HTTPException: If email exists or invalid role
    """
    try:
        # Check if email already exists
        result = await session.execute(
            select(User).where(User.email == register_request.email)
        )
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Validate role
        if register_request.role not in ["employee", "hr_admin", "super_admin"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role. Must be 'employee', 'hr_admin', or 'super_admin'"
            )
        
        # Create new user
        user_id = str(uuid.uuid4())
        password_str = str(register_request.password)
        hashed_password = get_password_hash(password_str)
        
        user = User(
            user_id=user_id,
            email=register_request.email,
            name=register_request.name,
            hashed_password=hashed_password,
            role=register_request.role,
            department=register_request.department,
            is_active=True
        )
        
        session.add(user)
        await session.commit()
        await session.refresh(user)
        
        logger.info(f"User registered: {user_id} ({register_request.email})")
        
        return UserResponse(
            user_id=user.user_id,
            email=user.email,
            name=user.name,
            role=user.role,
            department=user.department,
            is_active=user.is_active,
            created_at=user.created_at.isoformat() if user.created_at else ""
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error registering user: {e}")
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register user: {str(e)}"
        )


@router.post("/login", response_model=TokenResponse)
async def login(
    login_request: UserLoginRequest,
    session: AsyncSession = Depends(get_session)
):
    """Authenticate user and return JWT token."""
    try:
        result = await session.execute(
            select(User).where(User.email == login_request.email)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password"
            )
        
        if not verify_password(login_request.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password"
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive"
            )
        
        token_data = {
            "sub": user.user_id,
            "email": user.email,
            "role": user.role,
        }
        access_token = create_access_token(token_data)
        
        logger.info(f"User logged in: {user.user_id} ({user.email})")
        
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            user_id=user.user_id,
            role=user.role,
            email=user.email
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during login: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """Get current authenticated user's information."""
    return UserResponse(
        user_id=current_user.user_id,
        email=current_user.email,
        name=current_user.name,
        role=current_user.role,
        department=current_user.department,
        is_active=current_user.is_active,
        created_at=current_user.created_at.isoformat() if current_user.created_at else ""
    )


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    update_request: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """Update current user's profile."""
    try:
        if update_request.name is not None:
            current_user.name = update_request.name
        if update_request.department is not None:
            current_user.department = update_request.department
        
        await session.commit()
        await session.refresh(current_user)
        
        logger.info(f"User profile updated: {current_user.user_id}")
        
        return UserResponse(
            user_id=current_user.user_id,
            email=current_user.email,
            name=current_user.name,
            role=current_user.role,
            department=current_user.department,
            is_active=current_user.is_active,
            created_at=current_user.created_at.isoformat() if current_user.created_at else ""
        )
        
    except Exception as e:
        logger.error(f"Error updating user profile: {e}")
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update profile: {str(e)}"
        )


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """Get user information by ID."""
    if current_user.user_id != user_id and current_user.role not in ["hr_admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this user"
        )
    
    result = await session.execute(select(User).where(User.user_id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse(
        user_id=user.user_id,
        email=user.email,
        name=user.name,
        role=user.role,
        department=user.department,
        is_active=user.is_active,
        created_at=user.created_at.isoformat() if user.created_at else ""
    )


@router.get("/users/{user_id}/public", response_model=PublicUserResponse)
async def get_user_public(
    user_id: str,
    session: AsyncSession = Depends(get_session)
):
    """Get public user information by ID (no auth required)."""
    result = await session.execute(
        select(User).where(User.user_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return PublicUserResponse(
        user_id=user.user_id,
        name=user.name,
        email=user.email
    )


@router.get("/verify", response_model=dict)
async def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """Verify if a JWT token is valid."""
    token = credentials.credentials
    user_data = get_user_from_token(token)
    
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    return {
        "valid": True,
        "user_id": user_data.get("user_id"),
        "role": user_data.get("role"),
        "email": user_data.get("email")
    }
