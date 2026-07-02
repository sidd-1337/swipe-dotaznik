from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr

# Musí odpovídat nativnímu DB enumu user_role (models/user.py).
UserRole = Literal["admin", "psychologist"]


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: UserRole = "psychologist"


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = None
    role: UserRole | None = None
    is_active: bool | None = None
    password: str | None = None


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
