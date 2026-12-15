import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ai_qa_agent.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine_options = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    engine_options["connect_args"] = {"check_same_thread": False}
    if DATABASE_URL == "sqlite://":
        engine_options["poolclass"] = StaticPool

engine = create_engine(DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "local-development-only-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24
security = HTTPBearer(auto_error=False)


class AuthUser(Base):
    __tablename__ = "auth_users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    is_active = Column(Integer, default=1, nullable=False)
    role = Column(String(20), default="user", nullable=False)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    login_count = Column(Integer, default=0, nullable=False)
    failed_login_count = Column(Integer, default=0, nullable=False)
    email_verified = Column(Integer, default=0, nullable=False)
    email_verified_at = Column(DateTime(timezone=True), nullable=True)


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("auth_users.id"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("auth_users.id"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)


def create_auth_tables():
    Base.metadata.create_all(bind=engine)

    with engine.begin() as connection:
        existing_columns = {
            column["name"]
            for column in inspect(connection).get_columns("auth_users")
        }
        datetime_type = "TIMESTAMP WITH TIME ZONE" if engine.dialect.name == "postgresql" else "DATETIME"
        additions = {
            "role": "VARCHAR(20) NOT NULL DEFAULT 'user'",
            "last_login_at": datetime_type,
            "login_count": "INTEGER NOT NULL DEFAULT 0",
            "failed_login_count": "INTEGER NOT NULL DEFAULT 0",
            "email_verified": "INTEGER NOT NULL DEFAULT 0",
            "email_verified_at": datetime_type,
        }
        added_email_verified = "email_verified" not in existing_columns
        for column_name, column_type in additions.items():
            if column_name not in existing_columns:
                connection.execute(text(
                    f"ALTER TABLE auth_users ADD COLUMN {column_name} {column_type}"
                ))

        if added_email_verified:
            connection.execute(text(
                "UPDATE auth_users SET email_verified = 1, email_verified_at = CURRENT_TIMESTAMP"
            ))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_admin_emails() -> set[str]:
    configured = os.getenv("ADMIN_EMAILS", "")
    if not configured:
        configured = os.getenv("ADMIN_EMAIL", "")
    if not configured:
        configured = "anishsinha2112@gmail.com"
    return {
        normalize_email(email)
        for email in configured.split(",")
        if email.strip()
    }


def is_admin_email(email: str) -> bool:
    return normalize_email(email) in get_admin_emails()


def sync_admin_emails(db):
    admin_emails = get_admin_emails()
    if not admin_emails:
        return

    db.query(AuthUser).filter(AuthUser.email.in_(admin_emails)).update(
        {AuthUser.role: "admin"},
        synchronize_session=False,
    )
    db.commit()


def sync_admin_emails_from_env():
    db = SessionLocal()
    try:
        sync_admin_emails(db)
    finally:
        db.close()


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("Password must be at most 72 bytes")
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(user: AuthUser) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "exp": expires_at,
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def get_user_by_email(db, email: str):
    return db.query(AuthUser).filter(AuthUser.email == normalize_email(email)).first()


def create_user(db, full_name: str, email: str, password: str):
    normalized_email = normalize_email(email)
    user = AuthUser(
        full_name=full_name.strip(),
        email=normalized_email,
        password_hash=hash_password(password),
        role="admin" if is_admin_email(normalized_email) else "user",
        email_verified=0,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db, email: str, password: str):
    user = get_user_by_email(db, email)
    if not user or not user.is_active:
        return None

    if not verify_password(password, user.password_hash):
        user.failed_login_count = (user.failed_login_count or 0) + 1
        db.commit()
        return None

    user.failed_login_count = 0
    user.login_count = (user.login_count or 0) + 1
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return user


def _hash_verification_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_email_verification_token(db, user: AuthUser) -> str:
    now = datetime.now(timezone.utc)
    db.query(EmailVerificationToken).filter(
        EmailVerificationToken.user_id == user.id,
        EmailVerificationToken.used_at.is_(None),
    ).update({EmailVerificationToken.used_at: now})

    token = secrets.token_urlsafe(32)
    verification_record = EmailVerificationToken(
        user_id=user.id,
        token_hash=_hash_verification_token(token),
        expires_at=now + timedelta(hours=24),
    )
    db.add(verification_record)
    db.commit()
    return token


def verify_email_with_token(db, token: str):
    verification_record = db.query(EmailVerificationToken).filter(
        EmailVerificationToken.token_hash == _hash_verification_token(token),
    ).first()
    if not verification_record or verification_record.used_at is not None:
        return None

    if _as_utc(verification_record.expires_at) <= datetime.now(timezone.utc):
        return None

    user = db.query(AuthUser).filter(AuthUser.id == verification_record.user_id).first()
    if not user or not user.is_active:
        return None

    user.email_verified = 1
    user.email_verified_at = datetime.now(timezone.utc)
    verification_record.used_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return user


def _hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def create_password_reset_token(db, user: AuthUser) -> str:
    now = datetime.now(timezone.utc)
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({PasswordResetToken.used_at: now})

    token = secrets.token_urlsafe(32)
    reset_record = PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_reset_token(token),
        expires_at=now + timedelta(minutes=30),
    )
    db.add(reset_record)
    db.commit()
    return token


def reset_password_with_token(db, token: str, new_password: str):
    reset_record = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == _hash_reset_token(token),
    ).first()
    if not reset_record or reset_record.used_at is not None:
        return None

    if _as_utc(reset_record.expires_at) <= datetime.now(timezone.utc):
        return None

    user = db.query(AuthUser).filter(AuthUser.id == reset_record.user_id).first()
    if not user or not user.is_active:
        return None

    user.password_hash = hash_password(new_password)
    reset_record.used_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db=Depends(get_db),
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.query(AuthUser).filter(AuthUser.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is unavailable",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email before accessing the application",
        )
    return user


def get_current_admin(current_user=Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required",
        )
    return current_user
