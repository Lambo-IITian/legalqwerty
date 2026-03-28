import logging
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel
from app.core.security import (
    generate_otp,
    create_access_token,
    get_otp_expiry,
    is_otp_expired,
)
from app.services.cosmos_service import cosmos_service
from app.services.email_service import email_service
from app.core.dependencies import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)


# ── Request / Response Models ─────────────────────────────────

class OTPRequest(BaseModel):
    email:        str
    display_name: str | None = None


class OTPVerify(BaseModel):
    email:        str
    otp:          str
    display_name: str | None = None
    phone:        str | None = None
    city:         str | None = None
    state:        str | None = None
    consent:      bool = False


class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    user:         dict


# ── Endpoints ────────────────────────────────────────────────

@router.post("/request-otp")
async def request_otp(body: OTPRequest):
    """
    Step 1 of login/registration.
    Generates a 6-digit OTP, stores in Cosmos, sends via Azure email.
    Works identically for new and existing users.
    """
    otp        = generate_otp()
    expires_at = get_otp_expiry()

    # Store OTP in Cosmos (overwrites any previous OTP for this email)
    cosmos_service.save_otp(body.email, otp, expires_at)

    # Get display name — use existing if returning user
    existing = cosmos_service.get_user_by_email(body.email)
    name     = (
        body.display_name
        or (existing.get("display_name") if existing else None)
        or body.email
    )

    sent = email_service.send_otp(body.email, otp, name)
    if not sent:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Failed to send OTP email. Please try again in a moment.",
        )

    logger.info(f"OTP sent | email={body.email}")
    return {
        "message":   "OTP sent to your email. Valid for 10 minutes.",
        "email":     body.email,
    }


@router.post("/verify-otp", response_model=TokenResponse)
async def verify_otp(body: OTPVerify):
    """
    Step 2 of login/registration.
    Verifies OTP, creates/updates user record, issues JWT.
    """

    # Fetch stored OTP
    otp_record = cosmos_service.get_otp(body.email)
    if not otp_record:
        raise HTTPException(
            status_code=400,
            detail="OTP not found or already used. Request a new OTP.",
        )

    # Check expiry
    if is_otp_expired(otp_record["expires_at"]):
        cosmos_service.delete_otp(body.email)
        raise HTTPException(
            status_code=400,
            detail="OTP has expired. Please request a new one.",
        )

    # Check match
    if otp_record["otp"] != body.otp.strip():
        raise HTTPException(
            status_code=400,
            detail="Incorrect OTP. Please check and try again.",
        )

    # Delete OTP immediately — one-time use only
    cosmos_service.delete_otp(body.email)

    # Build user data to upsert
    from datetime import datetime, timezone
    user_data: dict = {"email": body.email}

    if body.display_name:
        user_data["display_name"] = body.display_name
    if body.phone:
        user_data["phone"] = body.phone
    if body.city:
        user_data["city"] = body.city
    if body.state:
        user_data["state"] = body.state
    if body.consent:
        user_data["consent_given"]    = True
        user_data["consent_given_at"] = datetime.now(timezone.utc).isoformat()

    # Ensure display_name always has a value
    existing = cosmos_service.get_user_by_email(body.email)
    if not user_data.get("display_name") and existing:
        user_data["display_name"] = existing.get("display_name", body.email)
    elif not user_data.get("display_name"):
        user_data["display_name"] = body.email

    user  = cosmos_service.upsert_user(user_data)
    token = create_access_token({"sub": body.email})

    logger.info(f"User authenticated | email={body.email}")
    return TokenResponse(access_token=token, user=user)


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    """
    Returns the logged-in user's profile.
    Protected — requires valid JWT in Authorization header.
    """
    return {
        "id":            current_user.get("id"),
        "email":         current_user.get("email"),
        "display_name":  current_user.get("display_name"),
        "phone":         current_user.get("phone"),
        "city":          current_user.get("city"),
        "state":         current_user.get("state"),
        "consent_given": current_user.get("consent_given", False),
        "created_at":    current_user.get("created_at"),
    }


@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    """
    Logout is client-side — just delete the token from localStorage.
    This endpoint exists for auditing purposes only.
    JWT tokens cannot be server-side invalidated without a token blacklist.
    For production, implement a Redis-based token blacklist if needed.
    """
    logger.info(f"User logged out | email={current_user['email']}")
    return {"message": "Logged out. Please delete your token from client storage."}