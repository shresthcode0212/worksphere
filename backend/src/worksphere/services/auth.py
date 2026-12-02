from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from worksphere.models.refresh_token import RefreshToken
from worksphere.models.user import User
from worksphere.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from worksphere.security.passwords import hash_password, verify_password
from worksphere.security.refresh_tokens import hash_refresh_token
from worksphere.security.tokens import create_access_token
from worksphere.services.refresh_tokens import create_refresh_token


def register_user(db: Session, data: RegisterRequest) -> User:
    """Register a new user with a securely hashed password."""

    existing_user = db.scalar(select(User).where(User.email == data.email))

    if existing_user:
        raise ValueError("An account with this email already exists.")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise ValueError("An account with this email already exists.") from None

    return user


def authenticate_user(db: Session, data: LoginRequest) -> User | None:
    """Verify user credentials and return the authenticated user."""

    user = db.scalar(select(User).where(User.email == data.email))

    if user is None:
        return None

    if not verify_password(data.password, user.password_hash):
        return None

    if not user.is_active:
        return None

    return user


def issue_tokens(db: Session, user: User) -> TokenResponse:
    """Create an access token and a persisted refresh token."""

    try:
        access_token = create_access_token(user.id)
        refresh_token = create_refresh_token(db, user.id)

        db.commit()
        db.refresh(user)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse.model_validate(user),
        )
    except Exception:
        db.rollback()
        raise


def rotate_refresh_token(
    db: Session,
    raw_token: str,
) -> TokenResponse | None:
    """Revoke an existing refresh token and issue a replacement."""

    hashed_token = hash_refresh_token(raw_token)
    now = datetime.now(UTC)

    try:
        statement = (
            select(RefreshToken)
            .where(
                RefreshToken.token_hash == hashed_token,
                RefreshToken.is_revoked.is_(False),
                RefreshToken.expires_at > now,
            )
            .with_for_update()
        )

        token_record = db.scalar(statement)

        if token_record is None:
            db.rollback()
            return None

        user = db.get(User, token_record.user_id)

        if user is None or not user.is_active:
            db.rollback()
            return None

        token_record.is_revoked = True
        token_record.revoked_at = now

        access_token = create_access_token(user.id)
        new_refresh_token = create_refresh_token(db, user.id)

        db.commit()
        db.refresh(user)

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            user=UserResponse.model_validate(user),
        )

    except Exception:
        db.rollback()
        raise
