from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest

from worksphere.core.config import settings
from worksphere.security.tokens import create_access_token, decode_access_token


def test_access_token_creation_and_decoding():
    user_id = uuid4()

    token = create_access_token(user_id)
    payload = decode_access_token(token)

    assert payload["sub"] == str(user_id)
    assert payload["type"] == "access"
    assert "exp" in payload


def test_invalid_token_is_rejected():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("invalid.token.value")


def test_expired_token_is_rejected():
    now = datetime.now(UTC)

    expired_payload = {
        "sub": str(uuid4()),
        "iat": now - timedelta(minutes=20),
        "exp": now - timedelta(minutes=10),
        "type": "access",
    }

    expired_token = jwt.encode(
        expired_payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(expired_token)


def test_wrong_token_type_is_rejected():
    now = datetime.now(UTC)

    payload = {
        "sub": str(uuid4()),
        "iat": now,
        "exp": now + timedelta(minutes=15),
        "type": "refresh",
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)
