from typing import Optional
from pydantic import BaseModel


class ItemBase(BaseModel):
    """Base item schema."""
    title: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = True


class ItemCreate(ItemBase):
    """Schema for creating an item."""
    title: str


class ItemUpdate(ItemBase):
    """Schema for updating an item."""
    pass


class ItemInDBBase(ItemBase):
    """Base schema for item in database."""
    id: Optional[int] = None
    title: str
    owner_id: int

    class Config:
        orm_mode = True


class Item(ItemInDBBase):
    """Schema for item response."""
    pass


class ItemInDB(ItemInDBBase):
    """Schema for item in database."""
    pass