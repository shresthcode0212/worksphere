import pytest
from sqlalchemy import select

from worksphere.models.organization import Organization
from worksphere.models.organization_membership import OrganizationMembership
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
        headers={"Authorization": f"Bearer {organization_admin['access_token']}"},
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


def test_admin_can_list_active_organization_members(client, db_session):
    platform = register_user(client, "membersplatform@example.com", "Platform Admin")
    admin = register_user(client, "membersadmin@example.com", "Organization Admin")
    register_user(client, "membersemployee@example.com", "Organization Employee")

    make_platform_admin(db_session, "membersplatform@example.com")

    create_response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Members Test",
            "slug": "members-test",
            "admin_email": "membersadmin@example.com",
        },
    )
    assert create_response.status_code == 201

    organization_id = create_response.json()["id"]
    employee_user = db_session.scalar(
        select(User).where(User.email == "membersemployee@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization_id,
            user_id=employee_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    response = client.get(
        "/api/v1/organizations/members",
        headers={"Authorization": f"Bearer {admin['access_token']}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert {member["email"] for member in data} == {
        "membersadmin@example.com",
        "membersemployee@example.com",
    }


def test_employee_cannot_list_organization_members(client, db_session):
    employee = register_user(client, "membersdenied@example.com", "Employee")
    create_organization_membership(
        db_session,
        "membersdenied@example.com",
        "employee",
    )

    response = client.get(
        "/api/v1/organizations/members",
        headers={"Authorization": f"Bearer {employee['access_token']}"},
    )

    assert response.status_code == 403


def test_list_organization_members_without_token_returns_401(client):
    response = client.get("/api/v1/organizations/members")

    assert response.status_code == 401


def create_organization_membership(db_session, email, role="admin"):
    user = db_session.scalar(select(User).where(User.email == email))

    organization = Organization(
        name=f"{role.title()} Organization",
        slug=f"{role}-organization-{user.id}",
        created_by=user.id,
    )
    db_session.add(organization)
    db_session.flush()

    membership = OrganizationMembership(
        organization_id=organization.id,
        user_id=user.id,
        role=role,
        status="active",
    )
    db_session.add(membership)
    db_session.flush()

    return organization, user


def test_admin_can_add_existing_user_to_organization(client, db_session):
    admin = register_user(client, "addmemberadmin@example.com", "Organization Admin")
    register_user(client, "addmemberuser@example.com", "New Member")
    organization, _ = create_organization_membership(
        db_session, "addmemberadmin@example.com", "admin"
    )

    response = client.post(
        "/api/v1/organizations/members",
        headers={"Authorization": f"Bearer {admin['access_token']}"},
        json={"email": "addmemberuser@example.com", "role": "employee"},
    )

    assert response.status_code == 201
    data = response.json()
    added_user = db_session.scalar(select(User).where(User.email == "addmemberuser@example.com"))
    assert data["user_id"] == str(added_user.id)
    assert data["email"] == "addmemberuser@example.com"
    assert data["full_name"] == "New Member"
    assert data["role"] == "employee"

    membership = db_session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization.id,
            OrganizationMembership.user_id
            == db_session.scalar(select(User).where(User.email == "addmemberuser@example.com")).id,
        )
    )
    assert membership is not None
    assert membership.status == "active"
    assert membership.role == "employee"


def test_adding_unknown_user_returns_404(client, db_session):
    admin = register_user(client, "addmissingadmin@example.com", "Organization Admin")
    create_organization_membership(db_session, "addmissingadmin@example.com", "admin")

    response = client.post(
        "/api/v1/organizations/members",
        headers={"Authorization": f"Bearer {admin['access_token']}"},
        json={"email": "missingmember@example.com", "role": "employee"},
    )

    assert response.status_code == 404


def test_adding_inactive_user_returns_404(client, db_session):
    admin = register_user(client, "addinactiveadmin@example.com", "Organization Admin")
    register_user(client, "inactiveaddmember@example.com", "Inactive Member")
    create_organization_membership(db_session, "addinactiveadmin@example.com", "admin")

    inactive_user = db_session.scalar(
        select(User).where(User.email == "inactiveaddmember@example.com")
    )
    inactive_user.is_active = False
    db_session.flush()

    response = client.post(
        "/api/v1/organizations/members",
        headers={"Authorization": f"Bearer {admin['access_token']}"},
        json={"email": "inactiveaddmember@example.com", "role": "employee"},
    )

    assert response.status_code == 404


def test_adding_user_with_existing_active_organization_returns_409(client, db_session):
    admin = register_user(client, "addexistingadmin@example.com", "Organization Admin")
    register_user(client, "alreadyorganized@example.com", "Existing Member")
    create_organization_membership(db_session, "addexistingadmin@example.com", "admin")
    create_organization_membership(db_session, "alreadyorganized@example.com", "admin")

    response = client.post(
        "/api/v1/organizations/members",
        headers={"Authorization": f"Bearer {admin['access_token']}"},
        json={"email": "alreadyorganized@example.com", "role": "employee"},
    )

    assert response.status_code == 409


def test_non_admin_cannot_add_organization_members(client, db_session):
    manager = register_user(client, "addmembermanager@example.com", "Organization Manager")
    register_user(client, "manageraddtarget@example.com", "Target Member")
    create_organization_membership(db_session, "addmembermanager@example.com", "manager")

    response = client.post(
        "/api/v1/organizations/members",
        headers={"Authorization": f"Bearer {manager['access_token']}"},
        json={"email": "manageraddtarget@example.com", "role": "employee"},
    )

    assert response.status_code == 403


def test_add_organization_member_without_token_returns_401(client):
    response = client.post(
        "/api/v1/organizations/members",
        json={"email": "someone@example.com", "role": "employee"},
    )

    assert response.status_code == 401


def test_add_organization_member_rejects_invalid_role(client, db_session):
    admin = register_user(client, "addinvalidroleadmin@example.com", "Organization Admin")
    create_organization_membership(db_session, "addinvalidroleadmin@example.com", "admin")

    response = client.post(
        "/api/v1/organizations/members",
        headers={"Authorization": f"Bearer {admin['access_token']}"},
        json={"email": "someone@example.com", "role": "admin"},
    )

    assert response.status_code == 422


def test_inactive_user_cannot_be_initial_organization_admin(client, db_session):
    platform = register_user(client, "inactiveplatform@example.com", "Platform Admin")
    register_user(client, "inactiveorgadmin@example.com", "Inactive Admin")
    make_platform_admin(db_session, "inactiveplatform@example.com")

    inactive_user = db_session.scalar(
        select(User).where(User.email == "inactiveorgadmin@example.com")
    )
    inactive_user.is_active = False
    db_session.flush()

    response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Inactive Admin Organization",
            "slug": "inactive-admin-org",
            "admin_email": "inactiveorgadmin@example.com",
        },
    )

    assert response.status_code == 404


def test_user_with_existing_active_membership_cannot_be_initial_admin(client, db_session):
    platform = register_user(client, "existingplatform@example.com", "Platform Admin")
    register_user(client, "existingorgadmin@example.com", "Existing Admin")
    make_platform_admin(db_session, "existingplatform@example.com")

    create_organization_membership(db_session, "existingorgadmin@example.com", "admin")

    response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Second Organization",
            "slug": "second-organization",
            "admin_email": "existingorgadmin@example.com",
        },
    )

    assert response.status_code == 409


def test_platform_admin_cannot_assign_themselves_as_initial_admin(client, db_session):
    platform = register_user(client, "selfadmin@example.com", "Platform Admin")
    make_platform_admin(db_session, "selfadmin@example.com")

    response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Self Admin Organization",
            "slug": "self-admin-organization",
            "admin_email": "selfadmin@example.com",
        },
    )

    assert response.status_code == 409


def test_duplicate_organization_slug_returns_409(client, db_session):
    platform = register_user(client, "duplicateslugplatform@example.com", "Platform Admin")
    register_user(client, "duplicateslugadmin@example.com", "Organization Admin")
    make_platform_admin(db_session, "duplicateslugplatform@example.com")

    headers = {"Authorization": f"Bearer {platform['access_token']}"}

    first_response = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={
            "name": "First Organization",
            "slug": "duplicate-test-org",
            "admin_email": "duplicateslugadmin@example.com",
        },
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={
            "name": "Second Organization",
            "slug": "duplicate-test-org",
            "admin_email": "duplicateslugadmin@example.com",
        },
    )

    assert second_response.status_code == 409


def test_platform_admin_is_not_automatically_organization_member(client, db_session):
    platform = register_user(client, "notmemberplatform@example.com", "Platform Admin")
    register_user(client, "notmemberorgadmin@example.com", "Organization Admin")
    make_platform_admin(db_session, "notmemberplatform@example.com")

    response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Separate Admin Organization",
            "slug": "separate-admin-organization",
            "admin_email": "notmemberorgadmin@example.com",
        },
    )

    assert response.status_code == 201

    platform_user = db_session.scalar(
        select(User).where(User.email == "notmemberplatform@example.com")
    )
    organization_admin = db_session.scalar(
        select(User).where(User.email == "notmemberorgadmin@example.com")
    )

    platform_membership = db_session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == platform_user.id,
            OrganizationMembership.status == "active",
        )
    )
    admin_membership = db_session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == organization_admin.id,
            OrganizationMembership.status == "active",
        )
    )

    assert platform_membership is None
    assert admin_membership is not None
    assert admin_membership.role == "admin"


def test_platform_admin_can_view_update_deactivate_and_reactivate_organization(client, db_session):
    platform = register_user(client, "orgmanagementplatform@example.com", "Platform Admin")
    register_user(client, "orgmanagementadmin@example.com", "Organization Admin")
    make_platform_admin(db_session, "orgmanagementplatform@example.com")

    create_response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Management Test",
            "slug": "management-test",
            "admin_email": "orgmanagementadmin@example.com",
        },
    )
    assert create_response.status_code == 201
    organization_id = create_response.json()["id"]
    headers = {"Authorization": f"Bearer {platform['access_token']}"}

    detail_response = client.get(
        f"/api/v1/organizations/{organization_id}",
        headers=headers,
    )
    assert detail_response.status_code == 200
    assert detail_response.json()["slug"] == "management-test"

    update_response = client.patch(
        f"/api/v1/organizations/{organization_id}",
        headers=headers,
        json={"name": "Updated Management Test", "slug": "updated-management-test"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated Management Test"
    assert update_response.json()["slug"] == "updated-management-test"

    deactivate_response = client.patch(
        f"/api/v1/organizations/{organization_id}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert deactivate_response.status_code == 200
    assert deactivate_response.json()["is_active"] is False

    reactivate_response = client.patch(
        f"/api/v1/organizations/{organization_id}/status",
        headers=headers,
        json={"is_active": True},
    )
    assert reactivate_response.status_code == 200
    assert reactivate_response.json()["is_active"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {"name": None},
        {"slug": None},
        {},
        {"name": "   "},
        {"slug": "   "},
    ],
)
def test_organization_update_rejects_invalid_payloads(client, db_session, payload):
    platform = register_user(
        client,
        "orgvalidationplatform@example.com",
        "Platform Admin",
    )
    register_user(
        client,
        "orgvalidationadmin@example.com",
        "Organization Admin",
    )
    make_platform_admin(db_session, "orgvalidationplatform@example.com")

    create_response = client.post(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={
            "name": "Validation Test",
            "slug": "validation-test",
            "admin_email": "orgvalidationadmin@example.com",
        },
    )
    assert create_response.status_code == 201

    organization_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/organizations/{organization_id}",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json=payload,
    )

    assert response.status_code == 422


def test_non_platform_admin_cannot_manage_organizations(client, db_session):
    admin = register_user(client, "orgmanagementdenied@example.com", "Regular User")
    organization, _ = create_organization_membership(
        db_session, "orgmanagementdenied@example.com", "admin"
    )
    organization_id = str(organization.id)
    headers = {"Authorization": f"Bearer {admin['access_token']}"}

    detail_response = client.get(
        f"/api/v1/organizations/{organization_id}",
        headers=headers,
    )
    assert detail_response.status_code == 403

    update_response = client.patch(
        f"/api/v1/organizations/{organization_id}",
        headers=headers,
        json={"name": "Unauthorized Change"},
    )
    assert update_response.status_code == 403

    status_response = client.patch(
        f"/api/v1/organizations/{organization_id}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert status_response.status_code == 403


def test_deactivation_preserves_membership_and_reactivation_restores_access(client, db_session):
    member = register_user(client, "orglifecyclemember@example.com", "Organization Member")
    organization, member_user = create_organization_membership(
        db_session, "orglifecyclemember@example.com", "admin"
    )

    platform = register_user(client, "orglifecycleplatform@example.com", "Platform Admin")
    make_platform_admin(db_session, "orglifecycleplatform@example.com")

    organization_id = str(organization.id)
    member_headers = {"Authorization": f"Bearer {member['access_token']}"}
    platform_headers = {"Authorization": f"Bearer {platform['access_token']}"}

    membership_url = "/api/v1/organizations/me/membership"
    projects_url = "/api/v1/projects"
    status_url = f"/api/v1/organizations/{organization_id}/status"

    assert client.get(membership_url, headers=member_headers).status_code == 200
    assert client.get(projects_url, headers=member_headers).status_code == 200

    deactivate_response = client.patch(
        status_url,
        headers=platform_headers,
        json={"is_active": False},
    )
    assert deactivate_response.status_code == 200

    membership = db_session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization.id,
            OrganizationMembership.user_id == member_user.id,
        )
    )
    assert membership is not None
    assert membership.status == "active"

    assert client.get(membership_url, headers=member_headers).status_code == 403
    assert client.get(projects_url, headers=member_headers).status_code == 403

    reactivate_response = client.patch(
        status_url,
        headers=platform_headers,
        json={"is_active": True},
    )
    assert reactivate_response.status_code == 200

    assert client.get(membership_url, headers=member_headers).status_code == 200
    assert client.get(projects_url, headers=member_headers).status_code == 200


@pytest.mark.parametrize("role", ["manager", "employee"])
def test_platform_admin_can_assign_organization_member(client, db_session, role):
    platform = register_user(client, "assignmentplatform@example.com", "Platform Admin")
    register_user(client, "assignmentadmin@example.com", "Organization Admin")
    register_user(client, "assignmentuser@example.com", "Assignment User")

    make_platform_admin(db_session, "assignmentplatform@example.com")

    headers = {"Authorization": f"Bearer {platform['access_token']}"}

    organization_response = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={
            "name": "Assignment Test Organization",
            "slug": "assignment-test-org",
            "admin_email": "assignmentadmin@example.com",
        },
    )
    assert organization_response.status_code == 201

    organization_id = organization_response.json()["id"]

    response = client.post(
        f"/api/v1/organizations/{organization_id}/members",
        headers=headers,
        json={
            "email": "assignmentuser@example.com",
            "role": role,
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "assignmentuser@example.com"
    assert response.json()["role"] == role


def test_non_platform_admin_cannot_assign_organization_member(client, db_session):
    platform = register_user(client, "assignmentaccessplatform@example.com", "Platform Admin")
    normal_user = register_user(client, "assignmentaccessnormal@example.com", "Normal User")
    register_user(client, "assignmentaccessadmin@example.com", "Organization Admin")
    register_user(client, "assignmentaccesstarget@example.com", "Target User")

    make_platform_admin(db_session, "assignmentaccessplatform@example.com")

    platform_headers = {"Authorization": f"Bearer {platform['access_token']}"}

    organization_response = client.post(
        "/api/v1/organizations",
        headers=platform_headers,
        json={
            "name": "Assignment Access Test",
            "slug": "assignment-access-test",
            "admin_email": "assignmentaccessadmin@example.com",
        },
    )
    assert organization_response.status_code == 201

    organization_id = organization_response.json()["id"]

    response = client.post(
        f"/api/v1/organizations/{organization_id}/members",
        headers={"Authorization": f"Bearer {normal_user['access_token']}"},
        json={
            "email": "assignmentaccesstarget@example.com",
            "role": "employee",
        },
    )

    assert response.status_code == 403


def test_platform_admin_can_search_eligible_organization_users(client, db_session):
    platform = register_user(client, "assignmentsearchplatform@example.com", "Platform Admin")
    register_user(client, "assignmentsearchadmin@example.com", "Organization Admin")
    register_user(client, "assignmentsearchuser@example.com", "Search Target User")

    make_platform_admin(db_session, "assignmentsearchplatform@example.com")

    headers = {"Authorization": f"Bearer {platform['access_token']}"}

    organization_response = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={
            "name": "Assignment Search Test",
            "slug": "assignment-search-test",
            "admin_email": "assignmentsearchadmin@example.com",
        },
    )
    assert organization_response.status_code == 201

    organization_id = organization_response.json()["id"]

    response = client.get(
        f"/api/v1/organizations/{organization_id}/members/search",
        headers=headers,
        params={"q": "Search Target"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["email"] == "assignmentsearchuser@example.com"


def test_non_platform_admin_cannot_search_assignment_users(client, db_session):
    platform = register_user(client, "searchaccessplatform@example.com", "Platform Admin")
    normal_user = register_user(client, "searchaccessnormal@example.com", "Normal User")
    register_user(client, "searchaccessadmin@example.com", "Organization Admin")

    make_platform_admin(db_session, "searchaccessplatform@example.com")

    headers = {"Authorization": f"Bearer {platform['access_token']}"}

    organization_response = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={
            "name": "Search Access Test",
            "slug": "search-access-test",
            "admin_email": "searchaccessadmin@example.com",
        },
    )
    assert organization_response.status_code == 201

    organization_id = organization_response.json()["id"]

    response = client.get(
        f"/api/v1/organizations/{organization_id}/members/search",
        headers={"Authorization": f"Bearer {normal_user['access_token']}"},
        params={"q": "Search"},
    )

    assert response.status_code == 403


def test_platform_admin_cannot_assign_member_to_inactive_organization(client, db_session):
    platform = register_user(client, "inactiveassignplatform@example.com", "Platform Admin")
    register_user(client, "inactiveassignadmin@example.com", "Organization Admin")
    register_user(client, "inactiveassigntarget@example.com", "Target User")

    make_platform_admin(db_session, "inactiveassignplatform@example.com")

    headers = {"Authorization": f"Bearer {platform['access_token']}"}

    organization_response = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={
            "name": "Inactive Assignment Test",
            "slug": "inactive-assignment-test",
            "admin_email": "inactiveassignadmin@example.com",
        },
    )
    assert organization_response.status_code == 201

    organization_id = organization_response.json()["id"]

    deactivate_response = client.patch(
        f"/api/v1/organizations/{organization_id}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert deactivate_response.status_code == 200

    response = client.post(
        f"/api/v1/organizations/{organization_id}/members",
        headers=headers,
        json={
            "email": "inactiveassigntarget@example.com",
            "role": "employee",
        },
    )

    assert response.status_code == 404
