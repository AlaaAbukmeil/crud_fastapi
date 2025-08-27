"""
CRUD operations for User model.
"""
from typing import Optional

from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.crud.base import CRUDBase
from app.schemas.user import User
from app.models.user import UserCreate, UserUpdate


class CRUDUser(CRUDBase[User, UserCreate, UserUpdate]):
    """CRUD operations for User."""
    
    def get_by_email(self, db: Session, *, email: str) -> Optional[User]:
        """Get user by email."""
        return db.query(User).filter(User.email == email).first()

    def create(self, db: Session, *, obj_in: UserCreate) -> User:
        """Create user with hashed password."""
        db_obj = User(
            email=obj_in.email,
            hashed_password=get_password_hash(obj_in.password),
            full_name=obj_in.full_name,
            is_superuser=obj_in.is_superuser,
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(
        self, db: Session, *, db_obj: User, obj_in: UserUpdate
    ) -> User:
        """Update user, hash password if provided."""
        update_data = obj_in.dict(exclude_unset=True)
        if "password" in update_data:
            hashed_password = get_password_hash(update_data["password"])
            del update_data["password"]
            update_data["hashed_password"] = hashed_password
        return super().update(db, db_obj=db_obj, obj_in=update_data)

    def authenticate(self, db: Session, *, email: str, password: str) -> Optional[User]:
        """Authenticate user by email and password."""
        user = self.get_by_email(db, email=email)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

    def is_active(self, user: User) -> bool:
        """Check if user is active."""
        return user.is_active

    def is_superuser(self, user: User) -> bool:
        """Check if user is superuser."""
        return user.is_superuser


# Create instance
user = CRUDUser(User)

# Helper functions
def get_user(db: Session, user_id: int) -> Optional[User]:
    return user.get(db=db, id=user_id)

def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return user.get_by_email(db=db, email=email)

def get_users(db: Session, skip: int = 0, limit: int = 100):
    return user.get_multi(db=db, skip=skip, limit=limit)

def create_user(db: Session, user_create: UserCreate) -> User:
    return user.create(db=db, obj_in=user_create)

def update_user(db: Session, user_id: int, user_update: UserUpdate) -> User:
    db_user = user.get(db=db, id=user_id)
    return user.update(db=db, db_obj=db_user, obj_in=user_update)

def delete_user(db: Session, user_id: int) -> User:
    return user.remove(db=db, id=user_id)