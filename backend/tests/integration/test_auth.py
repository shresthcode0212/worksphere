def get_refresh_cookie(response):
    return next(
        cookie for cookie in response.cookies.jar if cookie.name == "worksphere_refresh_token"
    )


def test_register_user_successfully(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "integration@example.com",
            "password": "StrongPassword123!",
            "full_name": "Integration User",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["user"]["email"] == "integration@example.com"
    assert data["user"]["full_name"] == "Integration User"
    assert data["user"]["is_active"] is True
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert "refresh_token" not in data

    cookie = get_refresh_cookie(response)

    assert cookie.value
    assert cookie.has_nonstandard_attr("HttpOnly")
    assert cookie.path == "/api/v1/auth"
    assert cookie.get_nonstandard_attr("SameSite") == "lax"


def test_register_duplicate_email_returns_conflict(client):
    payload = {
        "email": "duplicate@example.com",
        "password": "StrongPassword123!",
        "full_name": "Duplicate User",
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    second_response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_login_with_valid_credentials(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "password": "StrongPassword123!",
            "full_name": "Login User",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["user"]["email"] == "login@example.com"
    assert data["access_token"]
    assert "refresh_token" not in data

    cookie = get_refresh_cookie(response)

    assert cookie.value
    assert cookie.has_nonstandard_attr("HttpOnly")


def test_login_with_incorrect_password_returns_unauthorized(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "wrongpassword@example.com",
            "password": "StrongPassword123!",
            "full_name": "Password Test User",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrongpassword@example.com",
            "password": "IncorrectPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


def test_register_with_invalid_data_returns_validation_error(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": "short",
            "full_name": "A",
        },
    )

    assert response.status_code == 422


def test_get_me_with_valid_access_token(client):
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": "profile@example.com",
            "password": "StrongPassword123!",
            "full_name": "Profile User",
        },
    )

    assert registration.status_code == 201

    access_token = registration.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "profile@example.com"
    assert response.json()["full_name"] == "Profile User"
    assert response.json()["is_active"] is True


def test_get_me_without_token_returns_unauthorized(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_get_me_with_refresh_token_returns_unauthorized(client):
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": "refreshprofile@example.com",
            "password": "StrongPassword123!",
            "full_name": "Refresh Profile User",
        },
    )

    assert registration.status_code == 201

    refresh_token = get_refresh_cookie(registration).value

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {refresh_token}"},
    )

    assert response.status_code == 401


def test_get_me_with_invalid_token_returns_unauthorized(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401
