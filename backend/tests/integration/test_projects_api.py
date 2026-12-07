from sqlalchemy import select

from worksphere.models.organization import Organization
from worksphere.models.organization_membership import OrganizationMembership
from worksphere.models.project import Project
from worksphere.models.project_member import ProjectMember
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


def create_organization_membership(
    db_session,
    email,
    role="admin",
):
    user = db_session.scalar(select(User).where(User.email == email))

    organization = Organization(
        name=f"{role.title()} Organization",
        slug=f"{role}-organization",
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


def auth_headers(user):
    return {"Authorization": f"Bearer {user['access_token']}"}


def create_project_record(
    db_session,
    organization,
    user,
    name,
    slug,
):
    project = Project(
        organization_id=organization.id,
        name=name,
        slug=slug,
        created_by=user.id,
    )
    db_session.add(project)
    db_session.flush()
    return project


def assign_project_member(
    db_session,
    organization,
    project,
    user,
):
    membership = ProjectMember(
        organization_id=organization.id,
        project_id=project.id,
        user_id=user.id,
        role="member",
        added_by=user.id,
    )
    db_session.add(membership)
    db_session.flush()


# PROJECT CREATION TESTS


def test_admin_can_create_project(client, db_session):
    user = register_user(client, "projectadmin@example.com", "Project Admin")
    organization, db_user = create_organization_membership(
        db_session, "projectadmin@example.com", "admin"
    )

    response = client.post(
        "/api/v1/projects",
        headers=auth_headers(user),
        json={
            "name": "FC Kolhan Website",
            "slug": "fc-kolhan-website",
            "description": "Official club website.",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["name"] == "FC Kolhan Website"
    assert data["slug"] == "fc-kolhan-website"
    assert data["description"] == "Official club website."
    assert data["status"] == "active"
    assert data["organization_id"] == str(organization.id)
    assert data["created_by"] == str(db_user.id)

    project = db_session.scalar(select(Project).where(Project.id == data["id"]))
    assert project is not None


def test_manager_can_create_project(client, db_session):
    user = register_user(client, "projectmanager@example.com", "Project Manager")
    create_organization_membership(db_session, "projectmanager@example.com", "manager")

    response = client.post(
        "/api/v1/projects",
        headers=auth_headers(user),
        json={
            "name": "Manager Project",
            "slug": "manager-project",
        },
    )

    assert response.status_code == 201


def test_employee_cannot_create_project(client, db_session):
    user = register_user(client, "projectemployee@example.com", "Project Employee")
    create_organization_membership(db_session, "projectemployee@example.com", "employee")

    response = client.post(
        "/api/v1/projects",
        headers=auth_headers(user),
        json={
            "name": "Employee Project",
            "slug": "employee-project",
        },
    )

    assert response.status_code == 403


def test_user_without_membership_cannot_create_project(client):
    user = register_user(client, "nomembership@example.com", "No Membership")

    response = client.post(
        "/api/v1/projects",
        headers=auth_headers(user),
        json={
            "name": "Unauthorized Project",
            "slug": "unauthorized-project",
        },
    )

    assert response.status_code == 403


def test_project_creation_without_token_returns_401(client):
    response = client.post(
        "/api/v1/projects",
        json={
            "name": "Unauthorized Project",
            "slug": "unauthorized-project",
        },
    )

    assert response.status_code == 401


def test_duplicate_project_slug_returns_409(client, db_session):
    user = register_user(client, "duplicateproject@example.com", "Duplicate Project User")
    create_organization_membership(db_session, "duplicateproject@example.com", "admin")

    headers = auth_headers(user)
    payload = {
        "name": "First Project",
        "slug": "duplicate-project",
    }

    first_response = client.post(
        "/api/v1/projects",
        headers=headers,
        json=payload,
    )
    assert first_response.status_code == 201

    second_response = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "Second Project",
            "slug": "duplicate-project",
        },
    )

    assert second_response.status_code == 409


def test_invalid_project_slug_returns_422(client, db_session):
    user = register_user(client, "invalidslug@example.com", "Invalid Slug User")
    create_organization_membership(db_session, "invalidslug@example.com", "admin")

    response = client.post(
        "/api/v1/projects",
        headers=auth_headers(user),
        json={
            "name": "Invalid Project",
            "slug": "invalid--slug",
        },
    )

    assert response.status_code == 422


def test_client_cannot_choose_project_organization(client, db_session):
    user = register_user(client, "projecttenant@example.com", "Project Tenant User")
    create_organization_membership(db_session, "projecttenant@example.com", "admin")

    response = client.post(
        "/api/v1/projects",
        headers=auth_headers(user),
        json={
            "name": "Tenant Project",
            "slug": "tenant-project",
            "organization_id": "00000000-0000-0000-0000-000000000001",
        },
    )

    assert response.status_code == 422


# PROJECT LISTING TESTS


def test_admin_can_list_all_organization_projects(client, db_session):
    user = register_user(client, "listadmin@example.com", "List Admin")
    organization, db_user = create_organization_membership(
        db_session, "listadmin@example.com", "admin"
    )

    project_one = create_project_record(
        db_session,
        organization,
        db_user,
        "First Project",
        "first-project",
    )
    project_two = create_project_record(
        db_session,
        organization,
        db_user,
        "Second Project",
        "second-project",
    )

    response = client.get(
        "/api/v1/projects",
        headers=auth_headers(user),
    )

    assert response.status_code == 200

    returned_ids = {item["id"] for item in response.json()}
    assert returned_ids == {
        str(project_one.id),
        str(project_two.id),
    }


def test_manager_can_list_all_organization_projects(client, db_session):
    user = register_user(client, "listmanager@example.com", "List Manager")
    organization, db_user = create_organization_membership(
        db_session, "listmanager@example.com", "manager"
    )

    project_one = create_project_record(
        db_session,
        organization,
        db_user,
        "First Project",
        "manager-first-project",
    )
    project_two = create_project_record(
        db_session,
        organization,
        db_user,
        "Second Project",
        "manager-second-project",
    )

    response = client.get(
        "/api/v1/projects",
        headers=auth_headers(user),
    )

    assert response.status_code == 200

    returned_ids = {item["id"] for item in response.json()}
    assert returned_ids == {
        str(project_one.id),
        str(project_two.id),
    }


def test_employee_can_only_list_assigned_projects(client, db_session):
    user = register_user(client, "listemployee@example.com", "List Employee")
    organization, db_user = create_organization_membership(
        db_session, "listemployee@example.com", "employee"
    )

    assigned_project = create_project_record(
        db_session,
        organization,
        db_user,
        "Assigned Project",
        "assigned-project",
    )
    unassigned_project = create_project_record(
        db_session,
        organization,
        db_user,
        "Unassigned Project",
        "unassigned-project",
    )

    assign_project_member(db_session, organization, assigned_project, db_user)

    response = client.get(
        "/api/v1/projects",
        headers=auth_headers(user),
    )

    assert response.status_code == 200

    returned_ids = {item["id"] for item in response.json()}
    assert returned_ids == {str(assigned_project.id)}
    assert str(unassigned_project.id) not in returned_ids


def test_employee_without_project_assignments_sees_empty_list(
    client,
    db_session,
):
    user = register_user(client, "unassignedemployee@example.com", "Unassigned Employee")
    organization, db_user = create_organization_membership(
        db_session, "unassignedemployee@example.com", "employee"
    )

    create_project_record(
        db_session,
        organization,
        db_user,
        "Available Project",
        "available-project",
    )

    response = client.get(
        "/api/v1/projects",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_employee_cannot_see_another_organizations_projects(
    client,
    db_session,
):
    employee = register_user(client, "tenantemployee@example.com", "Tenant Employee")
    own_organization, employee_user = create_organization_membership(
        db_session, "tenantemployee@example.com", "employee"
    )

    own_project = create_project_record(
        db_session,
        own_organization,
        employee_user,
        "Own Project",
        "own-project",
    )
    assign_project_member(db_session, own_organization, own_project, employee_user)

    register_user(client, "otheradmin@example.com", "Other Admin")
    other_organization, other_db_user = create_organization_membership(
        db_session, "otheradmin@example.com", "admin"
    )

    other_project = create_project_record(
        db_session,
        other_organization,
        other_db_user,
        "Other Organization Project",
        "other-org-project",
    )

    response = client.get(
        "/api/v1/projects",
        headers=auth_headers(employee),
    )

    assert response.status_code == 200

    returned_ids = {item["id"] for item in response.json()}
    assert returned_ids == {str(own_project.id)}
    assert str(other_project.id) not in returned_ids


def test_user_without_membership_cannot_list_projects(client):
    user = register_user(client, "listnomembership@example.com", "No Membership")

    response = client.get(
        "/api/v1/projects",
        headers=auth_headers(user),
    )

    assert response.status_code == 403


def test_project_listing_without_token_returns_401(client):
    response = client.get("/api/v1/projects")

    assert response.status_code == 401


def test_admin_can_view_project_details(client, db_session):
    admin = register_user(client, "detailsadmin@example.com", "Details Admin")
    organization, db_user = create_organization_membership(
        db_session, "detailsadmin@example.com", "admin"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Admin Project",
        "admin-project",
    )

    response = client.get(
        f"/api/v1/projects/{project.id}",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(project.id)
    assert response.json()["name"] == "Admin Project"


def test_manager_can_view_project_details(client, db_session):
    manager = register_user(client, "detailsmanager@example.com", "Details Manager")
    organization, db_user = create_organization_membership(
        db_session, "detailsmanager@example.com", "manager"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Manager Project",
        "manager-project",
    )

    response = client.get(
        f"/api/v1/projects/{project.id}",
        headers=auth_headers(manager),
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(project.id)
    assert response.json()["name"] == "Manager Project"


def test_employee_can_view_assigned_project_details(client, db_session):
    employee = register_user(client, "assigneddetails@example.com", "Assigned Employee")
    organization, db_user = create_organization_membership(
        db_session, "assigneddetails@example.com", "employee"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Assigned Project",
        "assigned-project",
    )
    assign_project_member(db_session, organization, project, db_user)

    response = client.get(
        f"/api/v1/projects/{project.id}",
        headers=auth_headers(employee),
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(project.id)
    assert response.json()["name"] == "Assigned Project"


def test_employee_cannot_view_unassigned_project_details(client, db_session):
    employee = register_user(client, "unassigneddetails@example.com", "Unassigned Employee")
    organization, db_user = create_organization_membership(
        db_session, "unassigneddetails@example.com", "employee"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Unassigned Project",
        "unassigned-project",
    )

    response = client.get(
        f"/api/v1/projects/{project.id}",
        headers=auth_headers(employee),
    )

    assert response.status_code == 404


def test_employee_cannot_view_another_organizations_project_details(client, db_session):
    employee = register_user(client, "tenantdetails@example.com", "Tenant Employee")
    create_organization_membership(db_session, "tenantdetails@example.com", "employee")

    register_user(client, "otherdetailsadmin@example.com", "Other Admin")
    other_organization, other_db_user = create_organization_membership(
        db_session, "otherdetailsadmin@example.com", "admin"
    )

    other_project = create_project_record(
        db_session,
        other_organization,
        other_db_user,
        "Private Project",
        "private-project",
    )

    response = client.get(
        f"/api/v1/projects/{other_project.id}",
        headers=auth_headers(employee),
    )

    assert response.status_code == 404


def test_user_without_membership_cannot_view_project_details(client, db_session):
    user = register_user(client, "nomembershipdetails@example.com", "No Membership")

    response = client.get(
        "/api/v1/projects/00000000-0000-0000-0000-000000000001",
        headers=auth_headers(user),
    )

    assert response.status_code == 403


def test_project_details_without_token_returns_401(client):
    response = client.get("/api/v1/projects/00000000-0000-0000-0000-000000000001")

    assert response.status_code == 401


def test_nonexistent_project_returns_404(client, db_session):
    user = register_user(client, "nonexistentdetails@example.com", "Project Viewer")
    create_organization_membership(db_session, "nonexistentdetails@example.com", "admin")

    response = client.get(
        "/api/v1/projects/00000000-0000-0000-0000-000000000001",
        headers=auth_headers(user),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found."


# PROJECT UPDATE TESTS


def test_admin_can_update_project(client, db_session):
    admin = register_user(client, "updateadmin@example.com", "Update Admin")
    organization, db_user = create_organization_membership(
        db_session, "updateadmin@example.com", "admin"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Original Project",
        "original-project",
    )

    response = client.patch(
        f"/api/v1/projects/{project.id}",
        headers=auth_headers(admin),
        json={"name": "Updated Project"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Project"
    assert response.json()["slug"] == "original-project"


def test_manager_can_update_project(client, db_session):
    manager = register_user(client, "updatemanager@example.com", "Update Manager")
    organization, db_user = create_organization_membership(
        db_session, "updatemanager@example.com", "manager"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Original Project",
        "manager-original",
    )

    response = client.patch(
        f"/api/v1/projects/{project.id}",
        headers=auth_headers(manager),
        json={"name": "Manager Updated Project"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Manager Updated Project"


def test_employee_cannot_update_project(client, db_session):
    employee = register_user(client, "updateemployee@example.com", "Update Employee")
    organization, db_user = create_organization_membership(
        db_session, "updateemployee@example.com", "employee"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Original Project",
        "employee-project",
    )

    response = client.patch(
        f"/api/v1/projects/{project.id}",
        headers=auth_headers(employee),
        json={"name": "Unauthorized Update"},
    )

    assert response.status_code == 403


def test_user_cannot_update_another_organizations_project(client, db_session):
    admin = register_user(client, "ownupdateadmin@example.com", "Own Admin")
    create_organization_membership(db_session, "ownupdateadmin@example.com", "admin")

    register_user(client, "otherupdateadmin@example.com", "Other Admin")
    other_organization, other_db_user = create_organization_membership(
        db_session, "otherupdateadmin@example.com", "manager"
    )

    other_project = create_project_record(
        db_session,
        other_organization,
        other_db_user,
        "Private Project",
        "private-update-project",
    )

    response = client.patch(
        f"/api/v1/projects/{other_project.id}",
        headers=auth_headers(admin),
        json={"name": "Unauthorized Change"},
    )

    assert response.status_code == 404


def test_nonexistent_project_update_returns_404(client, db_session):
    admin = register_user(client, "missingupdate@example.com", "Missing Update")
    create_organization_membership(db_session, "missingupdate@example.com", "admin")

    response = client.patch(
        "/api/v1/projects/00000000-0000-0000-0000-000000000001",
        headers=auth_headers(admin),
        json={"name": "Updated Name"},
    )

    assert response.status_code == 404


def test_project_update_without_token_returns_401(client):
    response = client.patch(
        "/api/v1/projects/00000000-0000-0000-0000-000000000001",
        json={"name": "Updated Name"},
    )

    assert response.status_code == 401


def test_duplicate_project_slug_on_update_returns_409(client, db_session):
    admin = register_user(client, "duplicateslugupdate@example.com", "Duplicate Slug Admin")
    organization, db_user = create_organization_membership(
        db_session, "duplicateslugupdate@example.com", "admin"
    )

    create_project_record(
        db_session,
        organization,
        db_user,
        "Existing Project",
        "existing-project",
    )
    project_to_update = create_project_record(
        db_session,
        organization,
        db_user,
        "Another Project",
        "another-project",
    )

    response = client.patch(
        f"/api/v1/projects/{project_to_update.id}",
        headers=auth_headers(admin),
        json={"slug": "existing-project"},
    )

    assert response.status_code == 409


def test_partial_project_update_preserves_omitted_fields(client, db_session):
    admin = register_user(client, "partialupdate@example.com", "Partial Update Admin")
    organization, db_user = create_organization_membership(
        db_session, "partialupdate@example.com", "admin"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Original Name",
        "original-slug",
    )
    project.description = "Original description"
    db_session.flush()

    response = client.patch(
        f"/api/v1/projects/{project.id}",
        headers=auth_headers(admin),
        json={"name": "New Name"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "New Name"
    assert response.json()["slug"] == "original-slug"
    assert response.json()["description"] == "Original description"


def test_project_description_can_be_cleared(client, db_session):
    admin = register_user(client, "cleardescription@example.com", "Description Admin")
    organization, db_user = create_organization_membership(
        db_session, "cleardescription@example.com", "admin"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Description Project",
        "description-project",
    )
    project.description = "Description to remove"
    db_session.flush()

    response = client.patch(
        f"/api/v1/projects/{project.id}",
        headers=auth_headers(admin),
        json={"description": None},
    )

    assert response.status_code == 200
    assert response.json()["description"] is None


def test_invalid_project_update_returns_422(client, db_session):
    admin = register_user(client, "invalidupdate@example.com", "Invalid Update Admin")
    organization, db_user = create_organization_membership(
        db_session, "invalidupdate@example.com", "admin"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Original Project",
        "valid-project",
    )

    invalid_payloads = [
        {},
        {"name": None},
        {"name": "   "},
        {"slug": None},
        {"slug": "invalid--slug"},
    ]

    for payload in invalid_payloads:
        response = client.patch(
            f"/api/v1/projects/{project.id}",
            headers=auth_headers(admin),
            json=payload,
        )

        assert response.status_code == 422


# PROJECT ARCHIVING TESTS


def test_admin_can_archive_project(client, db_session):
    admin = register_user(client, "archiveadmin@example.com", "Archive Admin")
    organization, db_user = create_organization_membership(
        db_session, "archiveadmin@example.com", "admin"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Project to Archive",
        "project-to-archive",
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/archive",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "archived"

    archived_project = db_session.get(Project, project.id)
    assert archived_project is not None
    assert archived_project.status == "archived"


def test_manager_can_archive_project(client, db_session):
    manager = register_user(client, "archivemanager@example.com", "Archive Manager")
    organization, db_user = create_organization_membership(
        db_session, "archivemanager@example.com", "manager"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Manager Archive Project",
        "manager-archive-project",
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/archive",
        headers=auth_headers(manager),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "archived"


def test_employee_cannot_archive_project(client, db_session):
    employee = register_user(client, "archiveemployee@example.com", "Archive Employee")
    organization, db_user = create_organization_membership(
        db_session, "archiveemployee@example.com", "employee"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Employee Archive Project",
        "employee-archive-project",
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/archive",
        headers=auth_headers(employee),
    )

    assert response.status_code == 403

    assert db_session.get(Project, project.id).status == "active"


def test_user_cannot_archive_another_organizations_project(client, db_session):
    admin = register_user(client, "ownarchiveadmin@example.com", "Own Archive Admin")
    create_organization_membership(db_session, "ownarchiveadmin@example.com", "admin")

    register_user(client, "otherarchiveadmin@example.com", "Other Archive Admin")
    other_organization, other_db_user = create_organization_membership(
        db_session, "otherarchiveadmin@example.com", "manager"
    )

    other_project = create_project_record(
        db_session,
        other_organization,
        other_db_user,
        "Private Archive Project",
        "private-archive-project",
    )

    response = client.post(
        f"/api/v1/projects/{other_project.id}/archive",
        headers=auth_headers(admin),
    )

    assert response.status_code == 404
    assert db_session.get(Project, other_project.id).status == "active"


def test_nonexistent_project_archive_returns_404(client, db_session):
    admin = register_user(client, "missingarchive@example.com", "Missing Archive Admin")
    create_organization_membership(db_session, "missingarchive@example.com", "admin")

    response = client.post(
        "/api/v1/projects/00000000-0000-0000-0000-000000000001/archive",
        headers=auth_headers(admin),
    )

    assert response.status_code == 404


def test_project_archive_without_token_returns_401(client):
    response = client.post("/api/v1/projects/00000000-0000-0000-0000-000000000001/archive")

    assert response.status_code == 401


def test_archiving_already_archived_project_is_safe(client, db_session):
    admin = register_user(client, "repeatarchive@example.com", "Repeat Archive Admin")
    organization, db_user = create_organization_membership(
        db_session, "repeatarchive@example.com", "admin"
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
        "Repeated Archive Project",
        "repeated-archive-project",
    )

    url = f"/api/v1/projects/{project.id}/archive"
    headers = auth_headers(admin)

    first_response = client.post(url, headers=headers)
    second_response = client.post(url, headers=headers)

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert second_response.json()["status"] == "archived"

    archived_project = db_session.get(Project, project.id)
    assert archived_project is not None
    assert archived_project.status == "archived"


def test_admin_can_add_project_member(client, db_session):
    admin = register_user(client, "addmemberadmin@example.com", "Add Member Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "addmemberadmin@example.com", "admin"
    )

    register_user(client, "addmemberemployee@example.com", "Add Member Employee")
    employee_db_user = db_session.scalar(
        select(User).where(User.email == "addmemberemployee@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=employee_db_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Member Test Project",
        "member-test-project",
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(admin),
        json={
            "user_id": str(employee_db_user.id),
            "role": "member",
        },
    )

    assert response.status_code == 201
    assert response.json()["user_id"] == str(employee_db_user.id)
    assert response.json()["role"] == "member"

    project_member = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == employee_db_user.id,
        )
    )

    assert project_member is not None
    assert project_member.role == "member"


def test_admin_can_assign_project_manager(client, db_session):
    admin = register_user(client, "assignmanageradmin@example.com", "Assign Manager Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "assignmanageradmin@example.com", "admin"
    )

    register_user(client, "assignedmanager@example.com", "Assigned Manager")
    manager_db_user = db_session.scalar(
        select(User).where(User.email == "assignedmanager@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=manager_db_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Manager Assignment Project",
        "manager-assignment-project",
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(admin),
        json={
            "user_id": str(manager_db_user.id),
            "role": "manager",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "manager"

    project_manager = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.role == "manager",
        )
    )

    assert project_manager is not None
    assert project_manager.user_id == manager_db_user.id


def test_assigning_new_manager_removes_previous_manager(client, db_session):
    admin = register_user(client, "replacemanageradmin@example.com", "Replace Manager Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "replacemanageradmin@example.com", "admin"
    )

    register_user(client, "oldmanager@example.com", "Old Manager")
    register_user(client, "newmanager@example.com", "New Manager")

    old_manager_user = db_session.scalar(select(User).where(User.email == "oldmanager@example.com"))
    new_manager_user = db_session.scalar(select(User).where(User.email == "newmanager@example.com"))

    for user in (old_manager_user, new_manager_user):
        db_session.add(
            OrganizationMembership(
                organization_id=organization.id,
                user_id=user.id,
                role="employee",
                status="active",
            )
        )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Manager Replacement Project",
        "manager-replacement-project",
    )

    first_response = client.post(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(admin),
        json={"user_id": str(old_manager_user.id), "role": "manager"},
    )
    assert first_response.status_code == 201

    second_response = client.post(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(admin),
        json={"user_id": str(new_manager_user.id), "role": "manager"},
    )
    assert second_response.status_code == 201

    old_assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == old_manager_user.id,
        )
    )
    new_assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == new_manager_user.id,
        )
    )
    old_org_membership = db_session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization.id,
            OrganizationMembership.user_id == old_manager_user.id,
        )
    )

    assert old_assignment is None
    assert new_assignment is not None
    assert new_assignment.role == "manager"
    assert old_org_membership is not None
    assert old_org_membership.status == "active"


def test_adding_duplicate_project_member_returns_409(client, db_session):
    admin = register_user(client, "duplicateadmin@example.com", "Duplicate Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "duplicateadmin@example.com", "admin"
    )

    register_user(client, "duplicatemember@example.com", "Duplicate Member")
    member_user = db_session.scalar(select(User).where(User.email == "duplicatemember@example.com"))

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=member_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Duplicate Member Project",
        "duplicate-member-project",
    )

    url = f"/api/v1/projects/{project.id}/members"
    headers = auth_headers(admin)
    payload = {"user_id": str(member_user.id), "role": "member"}

    first_response = client.post(url, headers=headers, json=payload)
    second_response = client.post(url, headers=headers, json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_employee_cannot_add_project_member(client, db_session):
    register_user(client, "permissionadmin@example.com", "Permission Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "permissionadmin@example.com", "admin"
    )

    employee = register_user(client, "permissionemployee@example.com", "Permission Employee")
    employee_db_user = db_session.scalar(
        select(User).where(User.email == "permissionemployee@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=employee_db_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    register_user(client, "permissiontarget@example.com", "Permission Target")
    target_db_user = db_session.scalar(
        select(User).where(User.email == "permissiontarget@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=target_db_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Permission Test Project",
        "permission-test-project",
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(employee),
        json={"user_id": str(target_db_user.id), "role": "member"},
    )

    assert response.status_code == 403

    assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == target_db_user.id,
        )
    )
    assert assignment is None


def test_organization_manager_can_add_project_member(client, db_session):
    manager = register_user(client, "orgmanager@example.com", "Organization Manager")
    organization, manager_db_user = create_organization_membership(
        db_session, "orgmanager@example.com", "manager"
    )

    register_user(client, "manageraddtarget@example.com", "Manager Add Target")
    target_user = db_session.scalar(
        select(User).where(User.email == "manageraddtarget@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=target_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        manager_db_user,
        "Manager Permission Project",
        "manager-permission-project",
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(manager),
        json={"user_id": str(target_user.id), "role": "member"},
    )

    assert response.status_code == 201
    assert response.json()["role"] == "member"


def test_suspended_user_cannot_be_added_to_project(client, db_session):
    admin = register_user(client, "suspendedadmin@example.com", "Suspended Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "suspendedadmin@example.com", "admin"
    )

    register_user(client, "suspendedtarget@example.com", "Suspended Target")
    target_user = db_session.scalar(select(User).where(User.email == "suspendedtarget@example.com"))

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=target_user.id,
            role="employee",
            status="suspended",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Suspended Member Project",
        "suspended-member-project",
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(admin),
        json={"user_id": str(target_user.id), "role": "member"},
    )

    assert response.status_code == 409

    assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == target_user.id,
        )
    )
    assert assignment is None


def test_admin_can_list_project_members(client, db_session):
    admin = register_user(client, "listmembersadmin@example.com", "List Members Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "listmembersadmin@example.com", "admin"
    )

    register_user(client, "listmembersemployee@example.com", "List Members Employee")
    employee_user = db_session.scalar(
        select(User).where(User.email == "listmembersemployee@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=employee_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "List Members Project",
        "list-members-project",
    )
    assign_project_member(db_session, organization, project, employee_user)

    response = client.get(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["user_id"] == str(employee_user.id)
    assert response.json()[0]["full_name"] == "List Members Employee"
    assert response.json()[0]["email"] == "listmembersemployee@example.com"


def test_assigned_employee_can_list_project_members(client, db_session):
    register_user(client, "assignedlistadmin@example.com", "Assigned List Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "assignedlistadmin@example.com", "admin"
    )

    employee = register_user(client, "assignedlistemployee@example.com", "Assigned List Employee")
    employee_user = db_session.scalar(
        select(User).where(User.email == "assignedlistemployee@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=employee_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Assigned List Project",
        "assigned-list-project",
    )
    assign_project_member(db_session, organization, project, employee_user)

    response = client.get(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(employee),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["user_id"] == str(employee_user.id)
    assert response.json()[0]["full_name"] == "Assigned List Employee"
    assert response.json()[0]["email"] == "assignedlistemployee@example.com"


def test_unassigned_employee_cannot_list_project_members(client, db_session):
    register_user(client, "unassignedlistadmin@example.com", "Unassigned List Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "unassignedlistadmin@example.com", "admin"
    )

    employee = register_user(
        client,
        "unassignedlistemployee@example.com",
        "Unassigned List Employee",
    )
    employee_user = db_session.scalar(
        select(User).where(User.email == "unassignedlistemployee@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=employee_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Unassigned List Project",
        "unassigned-list-project",
    )

    response = client.get(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(employee),
    )

    assert response.status_code == 403


def test_admin_can_remove_project_member(client, db_session):
    admin = register_user(client, "removememberadmin@example.com", "Remove Member Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "removememberadmin@example.com", "admin"
    )

    register_user(client, "removememberemployee@example.com", "Remove Member Employee")
    employee_user = db_session.scalar(
        select(User).where(User.email == "removememberemployee@example.com")
    )

    employee_membership = OrganizationMembership(
        organization_id=organization.id,
        user_id=employee_user.id,
        role="employee",
        status="active",
    )
    db_session.add(employee_membership)
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Remove Member Project",
        "remove-member-project",
    )
    assign_project_member(db_session, organization, project, employee_user)

    response = client.delete(
        f"/api/v1/projects/{project.id}/members/{employee_user.id}",
        headers=auth_headers(admin),
    )

    assert response.status_code == 204

    assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == employee_user.id,
        )
    )
    assert assignment is None

    remaining_org_membership = db_session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization.id,
            OrganizationMembership.user_id == employee_user.id,
        )
    )
    assert remaining_org_membership is not None
    assert remaining_org_membership.status == "active"


def test_employee_cannot_remove_project_member(client, db_session):
    register_user(
        client,
        "removepermissionadmin@example.com",
        "Remove Permission Admin",
    )
    organization, admin_db_user = create_organization_membership(
        db_session, "removepermissionadmin@example.com", "admin"
    )

    employee = register_user(
        client,
        "removepermissionemployee@example.com",
        "Remove Permission Employee",
    )
    employee_user = db_session.scalar(
        select(User).where(User.email == "removepermissionemployee@example.com")
    )

    register_user(
        client,
        "removepermissiontarget@example.com",
        "Remove Permission Target",
    )
    target_user = db_session.scalar(
        select(User).where(User.email == "removepermissiontarget@example.com")
    )

    for user in (employee_user, target_user):
        db_session.add(
            OrganizationMembership(
                organization_id=organization.id,
                user_id=user.id,
                role="employee",
                status="active",
            )
        )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Remove Permission Project",
        "remove-permission-project",
    )
    assign_project_member(db_session, organization, project, target_user)

    response = client.delete(
        f"/api/v1/projects/{project.id}/members/{target_user.id}",
        headers=auth_headers(employee),
    )

    assert response.status_code == 403

    assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == target_user.id,
        )
    )
    assert assignment is not None


def test_admin_cannot_remove_member_from_another_organization(client, db_session):
    admin = register_user(client, "tenantremoveadmin@example.com", "Tenant Remove Admin")
    create_organization_membership(db_session, "tenantremoveadmin@example.com", "admin")

    register_user(
        client,
        "tenantremoveotheradmin@example.com",
        "Tenant Remove Other Admin",
    )
    other_organization, other_admin_user = create_organization_membership(
        db_session, "tenantremoveotheradmin@example.com", "manager"
    )

    register_user(client, "tenantremovetarget@example.com", "Tenant Remove Target")
    target_user = db_session.scalar(
        select(User).where(User.email == "tenantremovetarget@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=other_organization.id,
            user_id=target_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        other_organization,
        other_admin_user,
        "Other Organization Project",
        "other-organization-project",
    )
    assign_project_member(db_session, other_organization, project, target_user)

    response = client.delete(
        f"/api/v1/projects/{project.id}/members/{target_user.id}",
        headers=auth_headers(admin),
    )

    assert response.status_code == 404

    assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == target_user.id,
        )
    )
    assert assignment is not None


def test_admin_can_remove_project_manager(client, db_session):
    admin = register_user(client, "removemanageradmin@example.com", "Remove Manager Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "removemanageradmin@example.com", "admin"
    )

    register_user(client, "removemanageruser@example.com", "Remove Manager User")
    manager_user = db_session.scalar(
        select(User).where(User.email == "removemanageruser@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=manager_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Remove Manager Project",
        "remove-manager-project",
    )

    db_session.add(
        ProjectMember(
            organization_id=organization.id,
            project_id=project.id,
            user_id=manager_user.id,
            role="manager",
            added_by=admin_db_user.id,
        )
    )
    db_session.flush()

    response = client.delete(
        f"/api/v1/projects/{project.id}/members/{manager_user.id}",
        headers=auth_headers(admin),
    )

    assert response.status_code == 204

    remaining_manager = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.role == "manager",
        )
    )

    assert remaining_manager is None


def test_archived_project_cannot_be_updated(client, db_session):
    admin = register_user(client, "archivedupdate@example.com", "Archived Update Admin")
    organization, db_user = create_organization_membership(
        db_session, "archivedupdate@example.com", "admin"
    )
    project = create_project_record(
        db_session, organization, db_user, "Archived Project", "archived-update"
    )

    headers = auth_headers(admin)
    archive_response = client.post(f"/api/v1/projects/{project.id}/archive", headers=headers)
    assert archive_response.status_code == 200

    response = client.patch(
        f"/api/v1/projects/{project.id}",
        headers=headers,
        json={"name": "Changed After Archive"},
    )

    assert response.status_code == 403
    assert db_session.get(Project, project.id).name == "Archived Project"


def test_cannot_add_member_to_archived_project(client, db_session):
    admin = register_user(client, "archivedadd@example.com", "Archived Add Admin")
    organization, admin_user = create_organization_membership(
        db_session, "archivedadd@example.com", "admin"
    )
    project = create_project_record(
        db_session, organization, admin_user, "Archived Add Project", "archived-add"
    )

    register_user(client, "archivedtarget@example.com", "Archived Target")
    target_user = db_session.scalar(select(User).where(User.email == "archivedtarget@example.com"))
    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=target_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    headers = auth_headers(admin)
    archive_response = client.post(f"/api/v1/projects/{project.id}/archive", headers=headers)
    assert archive_response.status_code == 200

    response = client.post(
        f"/api/v1/projects/{project.id}/members",
        headers=headers,
        json={"user_id": str(target_user.id), "role": "member"},
    )

    assert response.status_code == 403
    assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == target_user.id,
        )
    )
    assert assignment is None


def test_cannot_remove_member_from_archived_project(client, db_session):
    admin = register_user(client, "archivedremove@example.com", "Archived Remove Admin")
    organization, admin_user = create_organization_membership(
        db_session, "archivedremove@example.com", "admin"
    )

    register_user(client, "archivedremoveuser@example.com", "Archived Remove User")
    target_user = db_session.scalar(
        select(User).where(User.email == "archivedremoveuser@example.com")
    )
    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=target_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session, organization, admin_user, "Archived Remove Project", "archived-remove"
    )
    assign_project_member(db_session, organization, project, target_user)

    headers = auth_headers(admin)
    archive_response = client.post(f"/api/v1/projects/{project.id}/archive", headers=headers)
    assert archive_response.status_code == 200

    response = client.delete(
        f"/api/v1/projects/{project.id}/members/{target_user.id}",
        headers=headers,
    )

    assert response.status_code == 403
    assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == target_user.id,
        )
    )
    assert assignment is not None


def test_admin_cannot_remove_project_member_with_assigned_tasks(client, db_session):
    admin = register_user(client, "protectedremoveadmin@example.com", "Protected Remove Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "protectedremoveadmin@example.com", "admin"
    )

    register_user(client, "protectedremoveemployee@example.com", "Protected Remove Employee")
    employee_user = db_session.scalar(
        select(User).where(User.email == "protectedremoveemployee@example.com")
    )

    db_session.add(
        OrganizationMembership(
            organization_id=organization.id,
            user_id=employee_user.id,
            role="employee",
            status="active",
        )
    )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Protected Removal Project",
        "protected-removal-project",
    )
    assign_project_member(db_session, organization, project, employee_user)

    task_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={
            "title": "Task assigned to protected member",
            "assigned_to": str(employee_user.id),
        },
    )
    assert task_response.status_code == 201

    response = client.delete(
        f"/api/v1/projects/{project.id}/members/{employee_user.id}",
        headers=auth_headers(admin),
    )

    assert response.status_code == 409

    assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == employee_user.id,
        )
    )
    assert assignment is not None


def test_cannot_replace_project_manager_with_assigned_tasks(client, db_session):
    admin = register_user(client, "managerprotectionadmin@example.com", "Manager Protection Admin")
    organization, admin_db_user = create_organization_membership(
        db_session, "managerprotectionadmin@example.com", "admin"
    )

    register_user(client, "protectedoldmanager@example.com", "Protected Old Manager")
    register_user(client, "protectednewmanager@example.com", "Protected New Manager")

    old_manager = db_session.scalar(
        select(User).where(User.email == "protectedoldmanager@example.com")
    )
    new_manager = db_session.scalar(
        select(User).where(User.email == "protectednewmanager@example.com")
    )

    for user in (old_manager, new_manager):
        db_session.add(
            OrganizationMembership(
                organization_id=organization.id,
                user_id=user.id,
                role="employee",
                status="active",
            )
        )
    db_session.flush()

    project = create_project_record(
        db_session,
        organization,
        admin_db_user,
        "Protected Manager Project",
        "protected-manager-project",
    )

    first_response = client.post(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(admin),
        json={"user_id": str(old_manager.id), "role": "manager"},
    )
    assert first_response.status_code == 201

    task_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={
            "title": "Task assigned to current manager",
            "assigned_to": str(old_manager.id),
        },
    )
    assert task_response.status_code == 201

    replacement_response = client.post(
        f"/api/v1/projects/{project.id}/members",
        headers=auth_headers(admin),
        json={"user_id": str(new_manager.id), "role": "manager"},
    )

    assert replacement_response.status_code == 409

    old_assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == old_manager.id,
        )
    )
    new_assignment = db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == new_manager.id,
        )
    )

    assert old_assignment is not None
    assert old_assignment.role == "manager"
    assert new_assignment is None
