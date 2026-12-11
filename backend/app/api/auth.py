"""Auth: register, login, me."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..core.security import create_access_token, hash_password, verify_password
from ..models.user import Organization, User, Role
from ..schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=UserOut, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter_by(email=payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    org = Organization(name=payload.organization_name or f"{payload.full_name or payload.email} org",
                       slug=payload.email.split("@")[0].lower().replace(".", "-"))
    db.add(org); db.commit(); db.refresh(org)
    user = User(email=payload.email, hashed_password=hash_password(payload.password),
                full_name=payload.full_name, role=Role.OWNER, organization_id=org.id)
    db.add(user); db.commit(); db.refresh(user)
    return user

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token(str(user.id), extra={"role": user.role.value, "org": user.organization_id})
    return TokenResponse(access_token=token)

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
