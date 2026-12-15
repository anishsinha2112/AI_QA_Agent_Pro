import os
from urllib.parse import quote

UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)

from fastapi import Depends, FastAPI, HTTPException, UploadFile, File, Form
from sqlalchemy.exc import IntegrityError

from .image_analyzer import analyze_screenshot
from .bug_report import generate_bug_report





from .auth import (
    AuthUser,
    authenticate_user,
    create_access_token,
    create_auth_tables,
    create_email_verification_token,
    create_password_reset_token,
    create_user,
    get_current_admin,
    get_current_user,
    get_db,
    get_user_by_email,
    reset_password_with_token,
    sync_admin_emails_from_env,
    verify_email_with_token,
)
from .email_service import send_password_reset_email, send_verification_email

from .models import (
    AdminStatsResponse,
    AdminStatusRequest,
    AdminUserResponse,
    AuthResponse,
    ChatRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RequirementRequest,
    ResetPasswordRequest,
    SignupRequest,
    UserResponse,
    VerifyEmailRequest,
)
from .generators import (
    generate_test_cases,
    generate_playwright_script,
    generate_test_strategy,
    chat_with_ai
)

print("🚀 LOADING NEW MAIN.PY")
print("generate_test_strategy imported successfully")

app = FastAPI(
    title="AI QA Agent API",
    version="1.0.0"
)

create_auth_tables()
sync_admin_emails_from_env()
FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "https://aiappagentpro-cmybkzrcj2rkrmkskhxho3.streamlit.app",
).rstrip("/")


# ==========================================================
# Authentication
# ==========================================================

@app.post("/auth/signup", response_model=AuthResponse)
def signup(request: SignupRequest, db=Depends(get_db)):
    if get_user_by_email(db, request.email):
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    try:
        user = create_user(
            db,
            full_name=request.full_name,
            email=request.email,
            password=request.password,
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    try:
        verification_token = create_email_verification_token(db, user)
        verification_link = f"{FRONTEND_URL}/?verify_token={quote(verification_token, safe='')}"
        send_verification_email(user.email, verification_link)
    except Exception as exc:
        print(f"Verification email failed: {exc}")

    return AuthResponse(
        access_token=create_access_token(user),
        user=UserResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            role=user.role,
            email_verified=False,
        ),
    )


@app.post("/auth/login", response_model=AuthResponse)
def login(request: LoginRequest, db=Depends(get_db)):
    user = authenticate_user(db, request.email, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Please verify your email before logging in")

    return AuthResponse(
        access_token=create_access_token(user),
        user=UserResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            role=user.role,
            email_verified=True,
        ),
    )


@app.get("/auth/me", response_model=UserResponse)
def auth_me(current_user=Depends(get_current_user)):
    return UserResponse(
        id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        role=current_user.role,
        email_verified=bool(current_user.email_verified),
    )


@app.post("/auth/verify-email", response_model=MessageResponse)
def verify_email(request: VerifyEmailRequest, db=Depends(get_db)):
    user = verify_email_with_token(db, request.token)
    if not user:
        raise HTTPException(status_code=400, detail="Verification link is invalid or expired")
    return MessageResponse(message="Email verified successfully")


@app.post("/auth/resend-verification", response_model=MessageResponse)
def resend_verification(request: ForgotPasswordRequest, db=Depends(get_db)):
    user = get_user_by_email(db, request.email)
    if user and not user.email_verified:
        try:
            verification_token = create_email_verification_token(db, user)
            verification_link = f"{FRONTEND_URL}/?verify_token={quote(verification_token, safe='')}"
            send_verification_email(user.email, verification_link)
        except Exception as exc:
            print(f"Verification email failed: {exc}")

    return MessageResponse(
        message="If an unverified account exists for that email, a verification link has been sent."
    )


@app.get("/admin/stats", response_model=AdminStatsResponse)
def admin_stats(
    current_admin=Depends(get_current_admin),
    db=Depends(get_db),
):
    return AdminStatsResponse(
        total_users=db.query(AuthUser).count(),
        active_users=db.query(AuthUser).filter(AuthUser.is_active == 1).count(),
        admin_users=db.query(AuthUser).filter(AuthUser.role == "admin").count(),
        users_with_logins=db.query(AuthUser).filter(AuthUser.login_count > 0).count(),
    )


@app.get("/admin/users", response_model=list[AdminUserResponse])
def admin_users(
    current_admin=Depends(get_current_admin),
    db=Depends(get_db),
):
    users = db.query(AuthUser).order_by(AuthUser.created_at.desc()).all()
    return [
        AdminUserResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            role=user.role,
            is_active=bool(user.is_active),
            password_configured=bool(user.password_hash),
            created_at=user.created_at,
            last_login_at=user.last_login_at,
            login_count=user.login_count or 0,
            failed_login_count=user.failed_login_count or 0,
        )
        for user in users
    ]


@app.patch("/admin/users/{user_id}/status", response_model=AdminUserResponse)
def update_user_status(
    user_id: int,
    request: AdminStatusRequest,
    current_admin=Depends(get_current_admin),
    db=Depends(get_db),
):
    if current_admin.id == user_id and not request.is_active:
        raise HTTPException(status_code=400, detail="You cannot disable your own admin account")

    user = db.query(AuthUser).filter(AuthUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_active = 1 if request.is_active else 0
    db.commit()
    db.refresh(user)

    return AdminUserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        is_active=bool(user.is_active),
        password_configured=bool(user.password_hash),
        created_at=user.created_at,
        last_login_at=user.last_login_at,
        login_count=user.login_count or 0,
        failed_login_count=user.failed_login_count or 0,
    )


@app.post("/admin/users/{user_id}/reset-password", response_model=MessageResponse)
def admin_send_password_reset(
    user_id: int,
    current_admin=Depends(get_current_admin),
    db=Depends(get_db),
):
    user = db.query(AuthUser).filter(AuthUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        reset_token = create_password_reset_token(db, user)
        reset_link = f"{FRONTEND_URL}/?reset_token={quote(reset_token, safe='')}"
        send_password_reset_email(user.email, reset_link)
    except Exception as exc:
        print(f"Admin password reset email failed: {exc}")
        raise HTTPException(status_code=500, detail="Unable to send password reset email")

    return MessageResponse(message="Password reset link sent successfully")


@app.post("/auth/forgot-password", response_model=MessageResponse)
def forgot_password(request: ForgotPasswordRequest, db=Depends(get_db)):
    user = get_user_by_email(db, request.email)
    if user:
        try:
            reset_token = create_password_reset_token(db, user)
            reset_link = f"{FRONTEND_URL}/?reset_token={quote(reset_token, safe='')}"
            send_password_reset_email(user.email, reset_link)
        except Exception as exc:
            print(f"Password reset email failed: {exc}")

    return MessageResponse(
        message="If an account exists for that email, a password reset link has been sent."
    )


@app.post("/auth/reset-password", response_model=MessageResponse)
def reset_password(request: ResetPasswordRequest, db=Depends(get_db)):
    try:
        user = reset_password_with_token(db, request.token, request.new_password)
    except ValueError:
        raise HTTPException(status_code=400, detail="Password is too long")

    if not user:
        raise HTTPException(status_code=400, detail="Reset link is invalid or expired")

    return MessageResponse(message="Password updated successfully")


# ==========================================================
# Home
# ==========================================================

@app.get("/")
def home():
    return {
        "message": "AI QA Agent Backend Running 🚀"
    }


# ==========================================================
# Generate Test Cases
# ==========================================================

@app.post("/generate-testcases")
def generate_tc(
    request: RequirementRequest,
    current_user=Depends(get_current_user),
):

    result = generate_test_cases(request.requirement)

    return {
        "status": "success",
        "result": result
    }


# ==========================================================
# Generate Playwright Script
# ==========================================================

@app.post("/generate-playwright")
def generate_pw(
    request: RequirementRequest,
    current_user=Depends(get_current_user),
):

    result = generate_playwright_script(request.requirement)

    return {
        "status": "success",
        "result": result
    }


# ==========================================================
# Generate Test Strategy
# ==========================================================

@app.post("/generate-test-strategy")
def generate_strategy(
    request: RequirementRequest,
    current_user=Depends(get_current_user),
):

    result = generate_test_strategy(request.requirement)

    return {
        "status": "success",
        "result": result
    }

# ==========================================================
# AI QA Assistant
# ==========================================================

@app.post("/chat")
def chat(
    request: ChatRequest,
    current_user=Depends(get_current_user),
):

    result = chat_with_ai(request.question)

    return {
        "status": "success",
        "result": result
    }

# ==========================================================
# Screenshot Analyzer
# ==========================================================

@app.post("/analyze-image")
async def analyze_image(
    file: UploadFile = File(...),
    context: str = Form(""),
    current_user=Depends(get_current_user),
):

    file_path = os.path.join(
        UPLOAD_DIR,
        file.filename
    )

    with open(file_path, "wb") as f:
        f.write(await file.read())

    result = analyze_screenshot(
        file_path,
        context
    )

    return {
        "status": "success",
        "result": result
    }

# ==========================================================
# AI Bug Report Generator
# ==========================================================

@app.post("/generate-bug-report")
async def generate_bug(
    file: UploadFile = File(...),
    error_log: str = Form(""),
    requirement: str = Form(""),
    current_user=Depends(get_current_user),
):

    try:

        file_path = os.path.join(
            UPLOAD_DIR,
            file.filename
        )

        with open(file_path, "wb") as f:
            f.write(await file.read())

        result = generate_bug_report(
            file_path,
            error_log,
            requirement
        )

        return {
            "status": "success",
            "result": result
        }

    except Exception as e:

        import traceback

        return {
            "status": "error",
            "error": str(e),
            "traceback": traceback.format_exc()
        }