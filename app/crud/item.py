"""
CRUD operations for Item model.
"""
from typing import List

from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemUpdate


class CRUDItem(CRUDBase[Item, ItemCreate, ItemUpdate]):
    """CRUD operations for Item."""
    
    def create_with_owner(
        self, db: Session, *, obj_in: ItemCreate, owner_id: int
    ) -> Item:
        """Create item with owner."""
        obj_in_data = obj_in.dict()
        db_obj = self.model(**obj_in_data, owner_id=owner_id)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get_multi_by_owner(
        self, db: Session, *, owner_id: int, skip: int = 0, limit: int = 100
    ) -> List[Item]:
        """Get items by owner."""
        return (
            db.query(self.model)
            .filter(Item.owner_id == owner_id)
            .offset(skip)
            .limit(limit)
            .all()
        )


# Create instance
item = CRUDItem(Item)

# Helper functions
def get_item(db: Session, item_id: int) -> Item:
    return item.get(db=db, id=item_id)

def get_items(db: Session, skip: int = 0, limit: int = 100) -> List[Item]:
    return item.get_multi(db=db, skip=skip, limit=limit)

def get_items_by_owner(
    db: Session, owner_id: int, skip: int = 0, limit: int = 100
) -> List[Item]:
    return item.get_multi_by_owner(
        db=db, owner_id=owner_id, skip=skip, limit=limit
    )

def create_item(db: Session, item_create: ItemCreate, owner_id: int) -> Item:
    return item.create_with_owner(db=db, obj_in=item_create, owner_id=owner_id)

def update_item(db: Session, item_id: int, item_update: ItemUpdate) -> Item:
    db_item = item.get(db=db, id=item_id)
    return item.update(db=db, db_obj=db_item, obj_in=item_update)

def delete_item(db: Session, item_id: int) -> Item:
    return item.remove(db=db, id=item_id)