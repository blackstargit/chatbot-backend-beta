from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from typing import Dict, Any

from ...core.config import settings
from ...services.auth_service import auth_service
from ...db.supabase import supabase

router = APIRouter()

@router.post("/token", response_model=Dict[str, str])
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    OAuth2 compatible token login, get an access token for future requests
    """
    # Authenticate with Supabase
    try:
        response = supabase.get_client().auth.sign_in_with_password({
            "email": form_data.username,
            "password": form_data.password
        })
        
        user = response.user
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Create access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = auth_service.create_access_token(
            data={"sub": user.id},
            expires_delta=access_token_expires
        )
        
        return {"access_token": access_token, "token_type": "bearer"}
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"},
        )

@router.post("/register", response_model=Dict[str, Any])
async def register_user(email: str, password: str, name: str = None):
    """
    Register a new user
    """
    try:
        response = supabase.get_client().auth.sign_up({
            "email": email,
            "password": password,
            "options": {
                "data": {
                    "name": name
                }
            }
        })
        
        return {
            "message": "User registered successfully",
            "user_id": response.user.id if response.user else None
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.post("/api-key", response_model=Dict[str, str])
async def create_api_key(user = Depends(auth_service.get_current_user)):
    """
    Create a new API key for the authenticated user
    """
    import secrets
    
    # Generate a random API key
    api_key = secrets.token_urlsafe(32)
    
    # Store the API key in Supabase
    response = supabase.get_client().table("api_keys").insert({
        "user_id": user.id,
        "key": api_key,
        "created_at": "now()"
    }).execute()
    
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create API key"
        )
    
    return {"api_key": api_key}
