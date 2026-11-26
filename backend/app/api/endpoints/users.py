from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user, require_staff_user
from backend.app.models.models import User
from backend.app.models.enums import UserRole
from backend.app.schemas.schemas import UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
def get_user_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/staff", response_model=List[UserResponse])
def list_staff_users(
    db: Session = Depends(get_db),
    _staff: User = Depends(require_staff_user)
):
    """
    Staff-only endpoint: list all staff users (agents & admins) for escalation assignment.
    """
    staff_members = db.query(User).filter(
        User.role.in_([UserRole.AGENT, UserRole.ADMIN])
    ).order_by(User.name.asc()).all()
    return staff_members
