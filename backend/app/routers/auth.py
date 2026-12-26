from fastapi import APIRouter, Request

from app.controllers import auth_controller
from app.schemas.auth import LoginRequest

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/login")
def login(request: Request, credentials: LoginRequest) -> dict[str, bool]:
    return auth_controller.login(request, credentials)


@router.post("/logout")
def logout(request: Request) -> dict[str, bool]:
    return auth_controller.logout(request)


@router.get("/session")
def session_status(request: Request) -> dict[str, bool]:
    return auth_controller.session_status(request)
