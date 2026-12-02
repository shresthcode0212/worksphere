from worksphere.security.refresh_tokens import (
    generate_refresh_token,
    hash_refresh_token,
)


def test_refresh_token_is_generated():
    token = generate_refresh_token()

    assert isinstance(token, str)
    assert len(token) > 50


def test_refresh_token_hash_is_sha256():
    token = generate_refresh_token()
    hashed = hash_refresh_token(token)

    assert len(hashed) == 64
    assert hashed != token


def test_same_token_produces_same_hash():
    token = generate_refresh_token()

    assert hash_refresh_token(token) == hash_refresh_token(token)


def test_different_tokens_produce_different_hashes():
    first_token = generate_refresh_token()
    second_token = generate_refresh_token()

    assert hash_refresh_token(first_token) != hash_refresh_token(second_token)
