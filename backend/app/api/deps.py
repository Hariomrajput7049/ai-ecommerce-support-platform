from typing import Generator, List, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from backend.app.core.database import SessionLocal, get_db
from backend.app.core.security import decode_access_token
from backend.app.core.exceptions import AppException
from backend.app.models.models import User
from backend.app.models.enums import UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def get_current_user(
    db: Session = Depends(get_db),
    token: Optional[str] = Depends(oauth2_scheme)
) -> User:
    if not token:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED",
            message="Missing or invalid authentication token"
        )
    payload = decode_access_token(token)
    if not payload:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED",
            message="Invalid or expired authentication token"
        )
    user_id = payload.get("sub")
    if not user_id:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED",
            message="Token payload is invalid"
        )
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED",
            message="User not found"
        )
    return user


def require_role(allowed_roles: List[UserRole]):
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        # Admin has all permissions of agent and customer
        if current_user.role == UserRole.ADMIN:
            return current_user
        if current_user.role in allowed_roles:
            return current_user
        raise AppException(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message="Insufficient permissions to perform this operation"
        )
    return role_checker


def require_staff_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role in [UserRole.AGENT, UserRole.ADMIN]:
        return current_user
    raise AppException(
        status_code=status.HTTP_403_FORBIDDEN,
        code="FORBIDDEN",
        message="Staff role required"
    )
