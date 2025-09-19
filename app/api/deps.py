from fastapi import Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_user
from app.db.models import User

def get_current_active_user(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user
