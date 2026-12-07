from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from worksphere.core.config import settings
from worksphere.db.dependencies import get_db
from worksphere.models.user import User
from worksphere.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserResponse,
)
from worksphere.security.dependencies import get_current_user
from worksphere.services.auth import (
    authenticate_user,
    issue_tokens,
    register_user,
    rotate_refresh_token,
)
from worksphere.services.refresh_tokens import revoke_refresh_token

router = APIRouter(prefix="/auth", tags=["Authentication"])

COOKIE_NAME = "worksphere_refresh_token"
COOKIE_PATH = "/api/v1/auth"


def set_refresh_cookie(response: Response, tokens: TokenResponse) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=tokens.refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path=COOKIE_PATH,
        secure=settings.refresh_cookie_secure,
        httponly=True,
        samesite=settings.refresh_cookie_samesite,
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=201,
)
def register(
    data: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    try:
        tokens = issue_tokens(db, register_user(db, data))
        set_refresh_cookie(response, tokens)
        return tokens
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/login", response_model=AuthResponse)
def login(
    data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    user = authenticate_user(db, data)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    tokens = issue_tokens(db, user)
    set_refresh_cookie(response, tokens)
    return tokens


@router.post("/refresh", response_model=AuthResponse)
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(
        default=None,
        alias=COOKIE_NAME,
    ),
    db: Session = Depends(get_db),
):
    if refresh_token is None:
        raise HTTPException(
            status_code=401,
            detail="Refresh token is required.",
        )

    tokens = rotate_refresh_token(db, refresh_token)

    if tokens is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token.",
        )

    set_refresh_cookie(response, tokens)
    return tokens


@router.post("/logout")
def logout(
    response: Response,
    refresh_token: str | None = Cookie(
        default=None,
        alias=COOKIE_NAME,
    ),
    db: Session = Depends(get_db),
):
    if refresh_token is None:
        raise HTTPException(
            status_code=401,
            detail="Refresh token is required.",
        )

    try:
        revoked = revoke_refresh_token(db, refresh_token)

        if not revoked:
            raise HTTPException(
                status_code=401,
                detail="Invalid or already revoked refresh token.",
            )

        db.commit()

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

    response.delete_cookie(
        key=COOKIE_NAME,
        path=COOKIE_PATH,
        secure=settings.refresh_cookie_secure,
        httponly=True,
        samesite=settings.refresh_cookie_samesite,
    )

    return {"message": "Logout successful."}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_me(
    data: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.full_name = data.full_name

    db.commit()
    db.refresh(current_user)

    return current_user
