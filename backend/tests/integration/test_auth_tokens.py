def get_refresh_cookie(response):
    return next(
        cookie for cookie in response.cookies.jar if cookie.name == "worksphere_refresh_token"
    )


def register_user(client, email):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Token Test User",
        },
    )

    assert response.status_code == 201
    return response


def test_refresh_token_rotation(client):
    registration = register_user(client, "rotation@example.com")

    old_refresh_token = get_refresh_cookie(registration).value

    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 200

    new_tokens = response.json()
    new_refresh_token = get_refresh_cookie(response).value

    assert new_tokens["access_token"]
    assert "refresh_token" not in new_tokens
    assert new_refresh_token
    assert new_refresh_token != old_refresh_token

    # The old refresh token must no longer work.
    replay_response = client.post(
        "/api/v1/auth/refresh",
        cookies={"worksphere_refresh_token": old_refresh_token},
    )

    assert replay_response.status_code == 401

    # The newly issued refresh token should work.
    new_response = client.post(
        "/api/v1/auth/refresh",
        cookies={"worksphere_refresh_token": new_refresh_token},
    )

    assert new_response.status_code == 200


def test_logout_revokes_refresh_token(client):
    registration = register_user(client, "logout@example.com")

    refresh_token = get_refresh_cookie(registration).value

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 200
    assert response.json()["message"] == "Logout successful."

    # The logout response should instruct the browser to delete the cookie.
    set_cookie_headers = response.headers.get_list("set-cookie")

    assert any(
        "worksphere_refresh_token=" in header and "max-age=0" in header.lower()
        for header in set_cookie_headers
    )
    # A logged-out refresh token must be rejected.
    refresh_response = client.post(
        "/api/v1/auth/refresh",
        cookies={"worksphere_refresh_token": refresh_token},
    )

    assert refresh_response.status_code == 401


def test_logout_without_cookie_returns_unauthorized(client):
    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 401


def test_logout_with_invalid_cookie_returns_unauthorized(client):
    response = client.post(
        "/api/v1/auth/logout",
        cookies={"worksphere_refresh_token": "invalid-token"},
    )

    assert response.status_code == 401


def test_refresh_without_cookie_returns_unauthorized(client):
    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 401
