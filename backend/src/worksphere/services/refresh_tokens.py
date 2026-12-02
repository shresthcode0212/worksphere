from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from worksphere.core.config import settings
from worksphere.models.refresh_token import RefreshToken
from worksphere.security.refresh_tokens import (
    generate_refresh_token,
    hash_refresh_token,
)


def create_refresh_token(db: Session, user_id: UUID) -> str:
    """Generate a refresh token and store only its hash."""

    raw_token = generate_refresh_token()
    now = datetime.now(UTC)

    token_record = RefreshToken(
        user_id=user_id,
        token_hash=hash_refresh_token(raw_token),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )

    db.add(token_record)
    db.flush()

    return raw_token


def get_valid_refresh_token(
    db: Session,
    raw_token: str,
) -> RefreshToken | None:
    """Return a valid, non-revoked refresh-token record."""

    hashed_token = hash_refresh_token(raw_token)

    statement = select(RefreshToken).where(
        RefreshToken.token_hash == hashed_token,
        RefreshToken.is_revoked.is_(False),
        RefreshToken.expires_at > datetime.now(UTC),
    )

    return db.scalar(statement)


def revoke_refresh_token(
    db: Session,
    raw_token: str,
) -> bool:
    """Revoke a refresh token if it exists and is still valid."""

    token_record = get_valid_refresh_token(db, raw_token)

    if token_record is None:
        return False

    token_record.is_revoked = True
    token_record.revoked_at = datetime.now(UTC)

    db.flush()

    return True
