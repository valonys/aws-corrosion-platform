"""
Authentication module for Corrosion Inspection Agent API
Provides JWT and AWS Cognito integration stubs for production use
"""

import os
import jwt
import boto3
from typing import Optional, Dict, Any
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timedelta

# Configuration
JWT_SECRET = os.getenv("JWT_SECRET", "your-secret-key-change-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

COGNITO_USER_POOL_ID = os.getenv("COGNITO_USER_POOL_ID")
COGNITO_CLIENT_ID = os.getenv("COGNITO_CLIENT_ID")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

# Initialize AWS Cognito client if configured
cognito_client = None
if COGNITO_USER_POOL_ID and COGNITO_CLIENT_ID:
    cognito_client = boto3.client('cognito-idp', region_name=AWS_REGION)

# Security scheme
security = HTTPBearer()

class User:
    """User model for authentication"""
    
    def __init__(self, user_id: str, email: str, roles: list = None):
        self.user_id = user_id
        self.email = email
        self.roles = roles or ["user"]
        self.is_authenticated = True

def create_jwt_token(user: User) -> str:
    """Create JWT token for user"""
    payload = {
        "user_id": user.user_id,
        "email": user.email,
        "roles": user.roles,
        "exp": datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS),
        "iat": datetime.utcnow()
    }
    
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def verify_jwt_token(token: str) -> Dict[str, Any]:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

async def verify_cognito_token(token: str) -> Dict[str, Any]:
    """Verify AWS Cognito token"""
    if not cognito_client:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Cognito authentication not configured"
        )
    
    try:
        # Get user info from Cognito
        response = cognito_client.get_user(AccessToken=token)
        
        # Extract user attributes
        user_attributes = {}
        for attr in response['UserAttributes']:
            user_attributes[attr['Name']] = attr['Value']
        
        return {
            "user_id": response['Username'],
            "email": user_attributes.get('email'),
            "cognito_attributes": user_attributes
        }
        
    except cognito_client.exceptions.NotAuthorizedException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Cognito token"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Cognito verification failed: {str(e)}"
        )

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """
    Get current authenticated user from JWT or Cognito token
    This is a dependency that can be used in FastAPI endpoints
    """
    token = credentials.credentials
    
    # Try JWT first
    try:
        payload = verify_jwt_token(token)
        return User(
            user_id=payload["user_id"],
            email=payload["email"],
            roles=payload.get("roles", ["user"])
        )
    except HTTPException:
        pass  # Try Cognito if JWT fails
    
    # Try Cognito
    if cognito_client:
        try:
            cognito_user = await verify_cognito_token(token)
            return User(
                user_id=cognito_user["user_id"],
                email=cognito_user["email"],
                roles=["user"]  # Default role, could be enhanced with Cognito groups
            )
        except HTTPException:
            pass
    
    # If both fail, raise unauthorized
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

async def get_optional_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Optional[User]:
    """
    Get current user if authenticated, otherwise None
    Useful for endpoints that work with or without authentication
    """
    if not credentials:
        return None
    
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None

def require_roles(required_roles: list):
    """
    Decorator factory for role-based access control
    Usage: @require_roles(["admin", "inspector"])
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if not any(role in current_user.roles for role in required_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {required_roles}"
            )
        return current_user
    
    return role_checker

# Predefined role dependencies
require_admin = require_roles(["admin"])
require_inspector = require_roles(["inspector", "admin"])

# Demo/testing functions
def create_demo_user(email: str = "demo@example.com") -> str:
    """Create a demo user token for testing"""
    demo_user = User(
        user_id="demo-user-123",
        email=email,
        roles=["user", "inspector"]
    )
    return create_jwt_token(demo_user)

def create_admin_token(email: str = "admin@example.com") -> str:
    """Create an admin token for testing"""
    admin_user = User(
        user_id="admin-user-123",
        email=email,
        roles=["admin", "inspector", "user"]
    )
    return create_jwt_token(admin_user)

# Example usage in FastAPI endpoints:
"""
from fastapi import FastAPI, Depends
from app.api.auth import get_current_user, require_inspector, User

@app.get("/protected")
async def protected_endpoint(current_user: User = Depends(get_current_user)):
    return {"message": f"Hello {current_user.email}"}

@app.get("/inspector-only")
async def inspector_only(current_user: User = Depends(require_inspector)):
    return {"message": "Inspector access granted"}
"""

# Export main components
__all__ = [
    "User",
    "get_current_user", 
    "get_optional_user",
    "require_roles",
    "require_admin",
    "require_inspector",
    "create_jwt_token",
    "create_demo_user",
    "create_admin_token"
]
