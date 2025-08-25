"""
Main API router that includes all endpoint routers.
"""
from fastapi import APIRouter

from app.api.v1 import auth, users, items

api_router = APIRouter()

# Include all routers
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(items.router, prefix="/items", tags=["items"])