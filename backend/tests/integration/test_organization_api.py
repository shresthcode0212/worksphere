from sqlalchemy import select

from worksphere.models.user import User


def register_user(client, email, full_name):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": full_name,
        },
    )
    assert response.status_code == 201
    return response.json()


def make_platform_admin(db_session, email):
    user = db_session.scalar(select(User).where(User.email == email))
    user.is_platform_admin = True
    db_session.flush()
    return user


def test_create_organization_successfully(client, db_session):
    platform = register_user(client, "platformapi@example.com", "Platform Admin")
    register_user(client, "orgapi@example.com", "Organization Admin")

    make_platform_admin(db_session, "platformapi@example.com")

    response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "FC Kolhan",
            "slug": "fc-kolhan",
            "admin_email": "orgapi@example.com",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["name"] == "FC Kolhan"
    assert data["slug"] == "fc-kolhan"
    assert data["is_active"] is True
    assert data["id"]


def test_create_organization_without_token_returns_401(client):
    response = client.post(
        "/api/v1/organizations",
        json={
            "name": "Test Organization",
            "slug": "test-organization",
            "admin_email": "admin@example.com",
        },
    )

    assert response.status_code == 401


def test_non_platform_admin_cannot_create_organization(client):
    user = register_user(client, "normalapi@example.com", "Normal User")
    register_user(client, "orgadminapi@example.com", "Organization Admin")

    response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {user['access_token']}"},
        json={
            "name": "Test Organization",
            "slug": "test-organization",
            "admin_email": "orgadminapi@example.com",
        },
    )

    assert response.status_code == 403


def test_unknown_admin_returns_404(client, db_session):
    platform = register_user(client, "platform404@example.com", "Platform Admin")
    make_platform_admin(db_session, "platform404@example.com")

    response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Missing Admin Organization",
            "slug": "missing-admin-org",
            "admin_email": "missing@example.com",
        },
    )

    assert response.status_code == 404


def test_invalid_organization_request_returns_422(client, db_session):
    platform = register_user(client, "platform422@example.com", "Platform Admin")
    make_platform_admin(db_session, "platform422@example.com")

    response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Test Organization",
            "slug": "invalid--slug",
            "admin_email": "admin@example.com",
        },
    )

    assert response.status_code == 422


def test_unexpected_request_fields_are_rejected(client, db_session):
    platform = register_user(client, "platformextra@example.com", "Platform Admin")
    make_platform_admin(db_session, "platformextra@example.com")

    response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Test Organization",
            "slug": "extra-fields-org",
            "admin_email": "admin@example.com",
            "created_by": "00000000-0000-0000-0000-000000000001",
            "is_active": False,
            "role": "platform_admin",
        },
    )

    assert response.status_code == 422


def test_platform_admin_can_list_organizations(client, db_session):
    platform = register_user(client, "listplatform@example.com", "Platform Admin")
    register_user(client, "listorgadmin@example.com", "Organization Admin")

    make_platform_admin(db_session, "listplatform@example.com")

    create_response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "WorkSphere Demo",
            "slug": "worksphere-demo",
            "admin_email": "listorgadmin@example.com",
        },
    )
    assert create_response.status_code == 201

    response = client.get(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "WorkSphere Demo"
    assert data[0]["slug"] == "worksphere-demo"
    assert data[0]["id"] == create_response.json()["id"]


def test_non_platform_admin_cannot_list_organizations(client):
    user = register_user(client, "listnormal@example.com", "Normal User")

    response = client.get(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {user['access_token']}"},
    )

    assert response.status_code == 403


def test_list_organizations_without_token_returns_401(client):
    response = client.get("/api/v1/organizations")

    assert response.status_code == 401


def test_user_can_get_active_organization_membership(client, db_session):
    platform = register_user(
        client,
        "membershipplatform@example.com",
        "Platform Admin",
    )
    organization_admin = register_user(
        client,
        "membershipadmin@example.com",
        "Organization Admin",
    )

    make_platform_admin(db_session, "membershipplatform@example.com")

    create_response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Membership Test",
            "slug": "membership-test",
            "admin_email": "membershipadmin@example.com",
        },
    )
    assert create_response.status_code == 201

    response = client.get(
        "/api/v1/organizations/me/membership",
        headers={
            "Authorization": f"Bearer {organization_admin['access_token']}"
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["organization_id"] == create_response.json()["id"]
    assert data["role"] == "admin"


def test_user_without_membership_gets_403(client):
    user = register_user(
        client,
        "nomembership@example.com",
        "No Membership",
    )

    response = client.get(
        "/api/v1/organizations/me/membership",
        headers={"Authorization": f"Bearer {user['access_token']}"},
    )

    assert response.status_code == 403


def test_membership_endpoint_without_token_returns_401(client):
    response = client.get("/api/v1/organizations/me/membership")

    assert response.status_code == 401
