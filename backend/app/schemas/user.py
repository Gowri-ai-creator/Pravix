"""
PRAVIX — User Pydantic Schemas

Request/response shapes for user registration and auth.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from backend.app.models.enums import UserRole


class UserCreate(BaseModel):
    """Schema for registering a new user."""
    role: UserRole
    name: str
    username: str
    email: Optional[str] = None
    password: str  # plain text — will be hashed in the service layer


class UserOut(BaseModel):
    """Schema for returning user data (never includes password)."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: UserRole
    name: str
    username: str
    email: Optional[str] = None
    created_at: datetime


class Token(BaseModel):
    """JWT token response."""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Decoded JWT token payload."""
    user_id: Optional[int] = None
    role: Optional[str] = None
