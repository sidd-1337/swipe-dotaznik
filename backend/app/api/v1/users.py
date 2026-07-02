from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_admin_user
from app.core.exceptions import BadRequestError, NotFoundError
from app.core.security import hash_password
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserResponse])
def list_users(db: Session = Depends(get_db), _admin: User = Depends(get_admin_user)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.post("", response_model=UserResponse, status_code=201)
def create_user(data: UserCreate, db: Session = Depends(get_db), _admin: User = Depends(get_admin_user)):
    # E-mail má unique constraint; bez pre-checku by duplicita skončila 500 při commitu.
    if db.query(User).filter(User.email == data.email).first():
        raise BadRequestError("Uživatel s tímto e-mailem už existuje")
    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        role=data.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(user_id: str, data: UserUpdate, db: Session = Depends(get_db), _admin: User = Depends(get_admin_user)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundError("User not found")
    update_data = data.model_dump(exclude_unset=True)
    new_password = update_data.pop("password", None)
    new_email = update_data.get("email")
    if new_email and new_email != user.email and db.query(User).filter(User.email == new_email).first():
        raise BadRequestError("Uživatel s tímto e-mailem už existuje")
    for field, value in update_data.items():
        # Všechny sloupce User jsou NOT NULL; explicitní null v PATCH těle přeskočíme,
        # jinak by shodil commit na 500.
        if value is None:
            continue
        setattr(user, field, value)
    if new_password:
        user.password_hash = hash_password(new_password)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: str, db: Session = Depends(get_db), _admin: User = Depends(get_admin_user)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundError("User not found")
    user.is_active = False
    db.commit()
