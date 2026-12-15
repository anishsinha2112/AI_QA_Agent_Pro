from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class RequirementRequest(BaseModel):
    requirement: str


class ChatRequest(BaseModel):
    question: str


class SignupRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=32)
    new_password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=32)


class MessageResponse(BaseModel):
    message: str


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: str = "user"
    email_verified: bool = False


class AdminUserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    password_configured: bool
    created_at: datetime
    last_login_at: datetime | None = None
    login_count: int
    failed_login_count: int


class AdminStatsResponse(BaseModel):
    total_users: int
    active_users: int
    admin_users: int
    users_with_logins: int


class AdminStatusRequest(BaseModel):
    is_active: bool


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse