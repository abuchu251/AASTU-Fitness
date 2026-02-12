"""Authentication middleware for workout-ingest-service."""
import os
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from loguru import logger

security = HTTPBearer(auto_error=False)

# JWT secret key (should match auth-service)
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")


def decode_access_token(token: str) -> Optional[dict]:
    """
    Decode and verify JWT token.
    
    Args:
        token: JWT token string
        
    Returns:
        Decoded token payload if valid, None otherwise
    """
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError as e:
        logger.warning(f"JWT decode error: {e}")
        return None


def get_user_from_token(token: str) -> Optional[dict]:
    """
    Extract user information from JWT token.
    
    Args:
        token: JWT token string
        
    Returns:
        Dictionary with user_id and role if valid, None if invalid
    """
    payload = decode_access_token(token)
    if payload:
        return {
            "user_id": payload.get("sub"),
            "role": payload.get("role"),
            "email": payload.get("email"),
        }
    return None


async def get_current_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[str]:
    """
    Dependency to get current user ID from JWT token.
    Returns None if no token or invalid token (for optional auth endpoints).
    
    Args:
        credentials: HTTP Bearer token credentials
        
    Returns:
        User ID if valid token, None otherwise
    """
    if not credentials:
        return None
    
    try:
        token = credentials.credentials
        user_data = get_user_from_token(token)
        if user_data:
            return user_data.get("user_id")
    except Exception as e:
        logger.warning(f"Error extracting user ID from token: {e}")
    
    return None


async def require_hr_admin(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """
    Dependency to require HR admin role.
    Raises HTTPException if token is invalid or user is not HR admin.
    
    Args:
        credentials: HTTP Bearer token credentials
        
    Returns:
        Dictionary with user information
        
    Raises:
        HTTPException: If token is invalid or user is not HR admin
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    user_data = get_user_from_token(token)
    
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_role = user_data.get("role")
    if user_role not in ["hr_admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="HR admin access required"
        )
    
    return user_data

