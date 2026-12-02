from worksphere.security.passwords import hash_password, verify_password


def test_password_is_hashed():
    password = "WorkSphere-Test-123"
    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2")


def test_correct_password_verifies():
    password = "WorkSphere-Test-123"
    hashed = hash_password(password)

    assert verify_password(password, hashed) is True


def test_incorrect_password_fails():
    hashed = hash_password("WorkSphere-Test-123")

    assert verify_password("Wrong-Password", hashed) is False


def test_same_password_produces_different_hashes():
    password = "WorkSphere-Test-123"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
