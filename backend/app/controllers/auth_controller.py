import secrets

from fastapi import HTTPException, Request, status

from app.config import get_settings
from app.password_hash import verify_password
from app.schemas.auth import LoginRequest


def login(request: Request, credentials: LoginRequest) -> dict[str, bool]:
    settings = get_settings()
    valid_id = secrets.compare_digest(
        credentials.admin_id.encode("utf-8"), settings.admin_id.encode("utf-8")
    )
    valid_password = verify_password(
        credentials.password, settings.admin_password_hash
    )
    if not (valid_id and valid_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Admin ID or Password.",
        )
    request.session.clear()
    request.session["is_admin"] = True
    return {"is_admin": True}


def logout(request: Request) -> dict[str, bool]:
    request.session.clear()
    return {"is_admin": False}


def session_status(request: Request) -> dict[str, bool]:
    return {"is_admin": request.session.get("is_admin") is True}


def require_admin(request: Request) -> None:
    if request.session.get("is_admin") is not True:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrator login required.",
        )
