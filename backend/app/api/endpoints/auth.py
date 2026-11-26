from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user
from backend.app.core.security import hash_password, verify_password, create_access_token
from backend.app.core.exceptions import AppException
from backend.app.models.models import User
from backend.app.models.enums import UserRole
from backend.app.schemas.schemas import UserRegister, UserLogin, Token, UserResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(req: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == req.email.lower()).first()
    if existing:
        raise AppException(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="EMAIL_EXISTS",
            message="A user with this email already exists."
        )

    user = User(
        name=req.name,
        email=req.email.lower(),
        password_hash=hash_password(req.password),
        role=req.role or UserRole.CUSTOMER
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(req: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email.lower()).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise AppException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            message="Invalid email or password."
        )

    token = create_access_token(data={"sub": str(user.id), "role": user.role.value, "email": user.email})
    return {"access_token": token, "token_type": "bearer"}


@router.post("/logout")
def logout():
    """
    Client-side token discard. The client removes the stored JWT from storage.
    """
    return {"message": "Successfully logged out. Please discard your client token."}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
