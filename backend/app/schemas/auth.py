"""Auth / user schemas."""
from pydantic import BaseModel, EmailStr, Field
class RegisterRequest(BaseModel):
    email: EmailStr; password: str = Field(min_length=8); full_name: str = ""; organization_name: str = ""
class LoginRequest(BaseModel):
    email: EmailStr; password: str
class TokenResponse(BaseModel):
    access_token: str; token_type: str = "bearer"; expires_in: int = 3600
class UserOut(BaseModel):
    id: int; email: EmailStr; full_name: str = ""; role: str; organization_id: int | None = None; is_active: bool = True
    model_config = {"from_attributes": True}
class UserUpdate(BaseModel):
    full_name: str | None = None; role: str | None = None; is_active: bool | None = None
