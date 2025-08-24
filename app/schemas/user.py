"""
User Pydantic schemas.
"""
from typing import Optional
from pydantic import BaseModel, EmailStr


class UserBase(BaseModel):
    """Base user schema."""
    email: Optional[EmailStr] = None
    is_active: Optional[bool] = True
    is_superuser: bool = False
    full_name: Optional[str] = None


class UserCreate(UserBase):
    """Schema for creating a user."""
    email: EmailStr
    password: str


class UserUpdate(UserBase):
    """Schema for updating a user."""
    password: Optional[str] = None


class UserInDBBase(UserBase):
    """Base schema for user in database."""
    id: Optional[int] = None

    class Config:
        orm_mode = True


class User(UserInDBBase):
    """Schema for user response."""
    pass


class UserInDB(UserInDBBase):
    """Schema for user in database with hashed password."""
    hashed_password: str


