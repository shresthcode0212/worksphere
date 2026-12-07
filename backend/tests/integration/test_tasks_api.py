from sqlalchemy import select

from worksphere.models.organization import Organization
from worksphere.models.organization_membership import OrganizationMembership
from worksphere.models.project import Project
from worksphere.models.project_member import ProjectMember
from worksphere.models.task import Task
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
        slug=f"{role}-{user.email.split('@')[0]}",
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
    name="Test Project",
    slug="test-project",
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


def test_admin_can_create_task(client, db_session):
    user = register_user(
        client,
        "taskadmin@example.com",
        "Task Admin",
    )

    organization, db_user = create_organization_membership(
        db_session,
        "taskadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={
            "title": "Build task management API",
            "description": "Implement task creation.",
            "priority": "high",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["title"] == "Build task management API"
    assert data["description"] == "Implement task creation."
    assert data["status"] == "todo"
    assert data["priority"] == "high"
    assert data["organization_id"] == str(organization.id)
    assert data["project_id"] == str(project.id)
    assert data["created_by"] == str(db_user.id)

    task = db_session.scalar(select(Task).where(Task.id == data["id"]))
    assert task is not None


def test_project_manager_can_create_task(client, db_session):
    user = register_user(
        client,
        "projecttaskmanager@example.com",
        "Project Task Manager",
    )

    organization, db_user = create_organization_membership(
        db_session,
        "projecttaskmanager@example.com",
        "employee",
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
    )

    from worksphere.models.project_member import ProjectMember

    project_manager = ProjectMember(
        organization_id=organization.id,
        project_id=project.id,
        user_id=db_user.id,
        role="manager",
        added_by=db_user.id,
    )
    db_session.add(project_manager)
    db_session.flush()

    response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={
            "title": "Manager-created task",
            "priority": "medium",
        },
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Manager-created task"


def test_employee_cannot_create_task(client, db_session):
    user = register_user(
        client,
        "taskemployee@example.com",
        "Task Employee",
    )

    organization, db_user = create_organization_membership(
        db_session,
        "taskemployee@example.com",
        "employee",
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={
            "title": "Unauthorized task",
        },
    )

    assert response.status_code == 403


def test_admin_can_list_project_tasks(client, db_session):
    user = register_user(
        client,
        "tasklistadmin@example.com",
        "Task List Admin",
    )

    organization, db_user = create_organization_membership(
        db_session,
        "tasklistadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
    )

    client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={"title": "First task"},
    )

    client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={"title": "Second task"},
    )

    response = client.get(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
    )

    assert response.status_code == 200

    tasks = response.json()
    assert len(tasks) == 2
    assert {task["title"] for task in tasks} == {
        "First task",
        "Second task",
    }


def test_assigned_employee_can_list_project_tasks(
    client,
    db_session,
):
    admin = register_user(
        client,
        "taskvisibilityadmin@example.com",
        "Task Visibility Admin",
    )

    organization, admin_user = create_organization_membership(
        db_session,
        "taskvisibilityadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        admin_user,
    )

    employee = register_user(
        client,
        "taskvisibilityemployee@example.com",
        "Task Visibility Employee",
    )

    employee_user = db_session.scalar(
        select(User).where(User.email == "taskvisibilityemployee@example.com")
    )

    employee_membership = OrganizationMembership(
        organization_id=organization.id,
        user_id=employee_user.id,
        role="employee",
        status="active",
    )

    db_session.add(employee_membership)
    db_session.flush()

    project_member = ProjectMember(
        organization_id=organization.id,
        project_id=project.id,
        user_id=employee_user.id,
        role="member",
        added_by=admin_user.id,
    )
    db_session.add(project_member)
    db_session.flush()

    client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={"title": "Visible project task"},
    )

    response = client.get(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(employee),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Visible project task"


def test_unassigned_employee_cannot_list_project_tasks(
    client,
    db_session,
):
    admin = register_user(
        client,
        "taskunassignedadmin@example.com",
        "Task Unassigned Admin",
    )

    organization, admin_user = create_organization_membership(
        db_session,
        "taskunassignedadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        admin_user,
    )

    employee = register_user(
        client,
        "taskunassignedemployee@example.com",
        "Task Unassigned Employee",
    )

    employee_user = db_session.scalar(
        select(User).where(User.email == "taskunassignedemployee@example.com")
    )

    membership = OrganizationMembership(
        organization_id=organization.id,
        user_id=employee_user.id,
        role="employee",
        status="active",
    )
    db_session.add(membership)
    db_session.flush()

    client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={"title": "Private project task"},
    )

    response = client.get(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(employee),
    )

    assert response.status_code == 403


def test_admin_can_get_task_details(client, db_session):
    user = register_user(
        client,
        "taskdetailadmin@example.com",
        "Task Detail Admin",
    )

    organization, db_user = create_organization_membership(
        db_session,
        "taskdetailadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
    )

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={
            "title": "Implement task details",
            "description": "Create the task detail endpoint.",
        },
    )

    task_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["id"] == task_id
    assert response.json()["title"] == "Implement task details"


def test_admin_can_update_task(client, db_session):
    user = register_user(
        client,
        "taskupdateadmin@example.com",
        "Task Update Admin",
    )

    organization, db_user = create_organization_membership(
        db_session,
        "taskupdateadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
    )

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={"title": "Original task"},
    )

    task_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(user),
        json={
            "title": "Updated task",
            "description": "Updated description",
            "priority": "urgent",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["title"] == "Updated task"
    assert data["description"] == "Updated description"
    assert data["priority"] == "urgent"


def test_employee_can_update_own_assigned_task(
    client,
    db_session,
):
    admin = register_user(
        client,
        "taskowneradmin@example.com",
        "Task Owner Admin",
    )

    organization, admin_user = create_organization_membership(
        db_session,
        "taskowneradmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        admin_user,
    )

    employee = register_user(
        client,
        "taskowneremployee@example.com",
        "Task Owner Employee",
    )

    employee_user = db_session.scalar(
        select(User).where(User.email == "taskowneremployee@example.com")
    )

    membership = OrganizationMembership(
        organization_id=organization.id,
        user_id=employee_user.id,
        role="employee",
        status="active",
    )
    db_session.add(membership)
    db_session.flush()

    project_member = ProjectMember(
        organization_id=organization.id,
        project_id=project.id,
        user_id=employee_user.id,
        role="member",
        added_by=admin_user.id,
    )
    db_session.add(project_member)
    db_session.flush()

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={
            "title": "Employee assigned task",
            "assigned_to": str(employee_user.id),
        },
    )

    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(employee),
        json={
            "status": "in_progress",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_employee_cannot_update_another_members_task(
    client,
    db_session,
):
    admin = register_user(
        client,
        "taskotheradmin@example.com",
        "Task Other Admin",
    )

    organization, admin_user = create_organization_membership(
        db_session,
        "taskotheradmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        admin_user,
    )

    employee = register_user(
        client,
        "taskotheremployee@example.com",
        "Task Other Employee",
    )

    register_user(
        client,
        "taskotherassignee@example.com",
        "Task Other Assignee",
    )

    employee_user = db_session.scalar(
        select(User).where(User.email == "taskotheremployee@example.com")
    )

    assignee_user = db_session.scalar(
        select(User).where(User.email == "taskotherassignee@example.com")
    )

    for project_user in (employee_user, assignee_user):
        membership = OrganizationMembership(
            organization_id=organization.id,
            user_id=project_user.id,
            role="employee",
            status="active",
        )
        db_session.add(membership)

    db_session.flush()

    for project_user in (employee_user, assignee_user):
        project_member = ProjectMember(
            organization_id=organization.id,
            project_id=project.id,
            user_id=project_user.id,
            role="member",
            added_by=admin_user.id,
        )
        db_session.add(project_member)

    db_session.flush()

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={
            "title": "Another member's task",
            "assigned_to": str(assignee_user.id),
        },
    )

    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(employee),
        json={"status": "completed"},
    )

    assert response.status_code == 403


def test_completing_task_sets_completed_at(
    client,
    db_session,
):
    user = register_user(
        client,
        "taskcompletionadmin@example.com",
        "Task Completion Admin",
    )

    organization, db_user = create_organization_membership(
        db_session,
        "taskcompletionadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
    )

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={"title": "Complete this task"},
    )

    task_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(user),
        json={"status": "completed"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["completed_at"] is not None


def test_updating_completed_task_preserves_completed_at(
    client,
    db_session,
):
    user = register_user(
        client,
        "taskpreservetimeadmin@example.com",
        "Task Preserve Time Admin",
    )

    organization, db_user = create_organization_membership(
        db_session,
        "taskpreservetimeadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
    )

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={"title": "Completed task"},
    )

    task_id = create_response.json()["id"]

    complete_response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(user),
        json={"status": "completed"},
    )

    assert complete_response.status_code == 200
    original_timestamp = complete_response.json()["completed_at"]
    assert original_timestamp is not None

    update_response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(user),
        json={"title": "Updated completed task"},
    )

    assert update_response.status_code == 200
    assert update_response.json()["title"] == "Updated completed task"
    assert update_response.json()["completed_at"] == original_timestamp


def test_reopening_task_clears_completed_at(
    client,
    db_session,
):
    user = register_user(
        client,
        "taskreopenadmin@example.com",
        "Task Reopen Admin",
    )

    organization, db_user = create_organization_membership(
        db_session,
        "taskreopenadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
    )

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={"title": "Reopen this task"},
    )

    task_id = create_response.json()["id"]

    complete_response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(user),
        json={"status": "completed"},
    )

    assert complete_response.status_code == 200
    assert complete_response.json()["completed_at"] is not None

    reopen_response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(user),
        json={"status": "in_progress"},
    )

    assert reopen_response.status_code == 200
    assert reopen_response.json()["status"] == "in_progress"
    assert reopen_response.json()["completed_at"] is None


def test_admin_can_delete_task(client, db_session):
    user = register_user(
        client,
        "taskdeleteadmin@example.com",
        "Task Delete Admin",
    )

    organization, db_user = create_organization_membership(
        db_session,
        "taskdeleteadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        db_user,
    )

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(user),
        json={"title": "Task to delete"},
    )

    task_id = create_response.json()["id"]

    response = client.delete(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 204

    deleted_task = db_session.scalar(select(Task).where(Task.id == task_id))
    assert deleted_task is None


def test_employee_cannot_delete_task(
    client,
    db_session,
):
    admin = register_user(
        client,
        "taskdeleteemployeeadmin@example.com",
        "Task Delete Admin",
    )

    organization, admin_user = create_organization_membership(
        db_session,
        "taskdeleteemployeeadmin@example.com",
        "admin",
    )

    project = create_project_record(
        db_session,
        organization,
        admin_user,
    )

    employee = register_user(
        client,
        "taskdeleteemployee@example.com",
        "Task Delete Employee",
    )

    employee_user = db_session.scalar(
        select(User).where(User.email == "taskdeleteemployee@example.com")
    )

    membership = OrganizationMembership(
        organization_id=organization.id,
        user_id=employee_user.id,
        role="employee",
        status="active",
    )
    db_session.add(membership)
    db_session.flush()

    project_member = ProjectMember(
        organization_id=organization.id,
        project_id=project.id,
        user_id=employee_user.id,
        role="member",
        added_by=admin_user.id,
    )
    db_session.add(project_member)
    db_session.flush()

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={
            "title": "Employee-owned task",
            "assigned_to": str(employee_user.id),
        },
    )

    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    response = client.delete(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(employee),
    )

    assert response.status_code == 403

    task = db_session.scalar(select(Task).where(Task.id == task_id))
    assert task is not None


def test_admin_cannot_access_another_organizations_task(
    client,
    db_session,
):
    admin_a = register_user(
        client,
        "tenantadmina@example.com",
        "Tenant Admin A",
    )

    _organization_a, _user_a = create_organization_membership(
        db_session,
        "tenantadmina@example.com",
        "admin",
    )

    admin_b = register_user(
        client,
        "tenantadminb@example.com",
        "Tenant Admin B",
    )

    organization_b, user_b = create_organization_membership(
        db_session,
        "tenantadminb@example.com",
        "admin",
    )

    project_b = create_project_record(
        db_session,
        organization_b,
        user_b,
        name="Organization B Project",
        slug="organization-b-project",
    )

    create_response = client.post(
        f"/api/v1/projects/{project_b.id}/tasks",
        headers=auth_headers(admin_b),
        json={"title": "Organization B private task"},
    )

    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(admin_a),
    )

    assert response.status_code == 404


def test_admin_cannot_update_another_organizations_task(
    client,
    db_session,
):
    admin_a = register_user(
        client,
        "updateadmina@example.com",
        "Update Admin A",
    )
    create_organization_membership(
        db_session,
        "updateadmina@example.com",
        "admin",
    )

    admin_b = register_user(
        client,
        "updateadminb@example.com",
        "Update Admin B",
    )
    organization_b, user_b = create_organization_membership(
        db_session,
        "updateadminb@example.com",
        "admin",
    )

    project_b = create_project_record(
        db_session,
        organization_b,
        user_b,
        name="Private Project",
        slug="private-project",
    )

    create_response = client.post(
        f"/api/v1/projects/{project_b.id}/tasks",
        headers=auth_headers(admin_b),
        json={"title": "Private Task"},
    )

    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(admin_a),
        json={"title": "Unauthorized Change"},
    )

    assert response.status_code == 404


def test_admin_cannot_delete_another_organizations_task(
    client,
    db_session,
):
    admin_a = register_user(
        client,
        "deleteadmina@example.com",
        "Delete Admin A",
    )
    create_organization_membership(
        db_session,
        "deleteadmina@example.com",
        "admin",
    )

    admin_b = register_user(
        client,
        "deleteadminb@example.com",
        "Delete Admin B",
    )
    organization_b, user_b = create_organization_membership(
        db_session,
        "deleteadminb@example.com",
        "admin",
    )

    project_b = create_project_record(
        db_session,
        organization_b,
        user_b,
        name="Delete Private Project",
        slug="delete-private-project",
    )

    create_response = client.post(
        f"/api/v1/projects/{project_b.id}/tasks",
        headers=auth_headers(admin_b),
        json={"title": "Private Task"},
    )

    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    response = client.delete(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(admin_a),
    )

    assert response.status_code == 404


def test_project_manager_can_update_any_task(
    client,
    db_session,
):
    manager = register_user(
        client,
        "taskmanager@example.com",
        "Task Manager",
    )
    organization, manager_user = create_organization_membership(
        db_session,
        "taskmanager@example.com",
        "admin",
    )

    register_user(
        client,
        "taskemployee@example.com",
        "Task Employee",
    )
    employee_user = db_session.scalar(select(User).where(User.email == "taskemployee@example.com"))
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
        manager_user,
    )

    db_session.add(
        ProjectMember(
            organization_id=organization.id,
            project_id=project.id,
            user_id=manager_user.id,
            role="manager",
            added_by=manager_user.id,
        )
    )
    db_session.add(
        ProjectMember(
            organization_id=organization.id,
            project_id=project.id,
            user_id=employee_user.id,
            role="member",
            added_by=manager_user.id,
        )
    )
    db_session.flush()

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(manager),
        json={
            "title": "Employee Task",
            "assigned_to": str(employee_user.id),
        },
    )

    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(manager),
        json={"title": "Updated by Project Manager"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated by Project Manager"


def test_organization_manager_can_create_task(
    client,
    db_session,
):
    manager = register_user(
        client,
        "orgmanager@example.com",
        "Organization Manager",
    )
    organization, manager_user = create_organization_membership(
        db_session,
        "orgmanager@example.com",
        "manager",
    )

    project = create_project_record(
        db_session,
        organization,
        manager_user,
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(manager),
        json={"title": "Manager Created Task"},
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Manager Created Task"


def test_admin_cannot_assign_task_to_non_project_member(
    client,
    db_session,
):
    admin = register_user(
        client,
        "invalidassigneeadmin@example.com",
        "Invalid Assignee Admin",
    )
    organization, admin_user = create_organization_membership(
        db_session,
        "invalidassigneeadmin@example.com",
        "admin",
    )

    register_user(
        client,
        "nonprojectemployee@example.com",
        "Non Project Employee",
    )
    employee_user = db_session.scalar(
        select(User).where(User.email == "nonprojectemployee@example.com")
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
        admin_user,
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={
            "title": "Task With Invalid Assignee",
            "assigned_to": str(employee_user.id),
        },
    )

    assert response.status_code == 409


def test_admin_can_clear_task_assignee(
    client,
    db_session,
):
    admin = register_user(
        client,
        "clearassigneeadmin@example.com",
        "Clear Assignee Admin",
    )
    organization, admin_user = create_organization_membership(
        db_session,
        "clearassigneeadmin@example.com",
        "admin",
    )

    register_user(
        client,
        "clearassigneeemployee@example.com",
        "Clear Assignee Employee",
    )
    employee_user = db_session.scalar(
        select(User).where(User.email == "clearassigneeemployee@example.com")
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
        admin_user,
    )

    db_session.add(
        ProjectMember(
            organization_id=organization.id,
            project_id=project.id,
            user_id=employee_user.id,
            role="member",
            added_by=admin_user.id,
        )
    )
    db_session.flush()

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={
            "title": "Assigned Task",
            "assigned_to": str(employee_user.id),
        },
    )

    assert create_response.status_code == 201

    task_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(admin),
        json={"assigned_to": None},
    )

    assert response.status_code == 200
    assert response.json()["assigned_to"] is None


def test_invalid_task_priority_is_rejected(
    client,
    db_session,
):
    admin = register_user(
        client,
        "invalidpriority@example.com",
        "Invalid Priority Admin",
    )
    organization, admin_user = create_organization_membership(
        db_session,
        "invalidpriority@example.com",
        "admin",
    )
    project = create_project_record(
        db_session,
        organization,
        admin_user,
    )

    response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={
            "title": "Invalid Priority Task",
            "priority": "critical",
        },
    )

    assert response.status_code == 422


def test_invalid_task_status_is_rejected(
    client,
    db_session,
):
    admin = register_user(
        client,
        "invalidstatus@example.com",
        "Invalid Status Admin",
    )
    organization, admin_user = create_organization_membership(
        db_session,
        "invalidstatus@example.com",
        "admin",
    )
    project = create_project_record(
        db_session,
        organization,
        admin_user,
    )

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={"title": "Status Test Task"},
    )

    assert create_response.status_code == 201

    task_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(admin),
        json={"status": "cancelled"},
    )

    assert response.status_code == 422


def test_empty_task_update_is_rejected(
    client,
    db_session,
):
    admin = register_user(
        client,
        "emptyupdate@example.com",
        "Empty Update Admin",
    )
    organization, admin_user = create_organization_membership(
        db_session,
        "emptyupdate@example.com",
        "admin",
    )
    project = create_project_record(
        db_session,
        organization,
        admin_user,
    )

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={"title": "Empty Update Test"},
    )

    assert create_response.status_code == 201

    task_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(admin),
        json={},
    )

    assert response.status_code == 422


def test_project_manager_can_delete_task(
    client,
    db_session,
):
    manager = register_user(
        client,
        "deletemanager@example.com",
        "Delete Manager",
    )
    organization, manager_user = create_organization_membership(
        db_session,
        "deletemanager@example.com",
        "admin",
    )
    project = create_project_record(
        db_session,
        organization,
        manager_user,
    )

    db_session.add(
        ProjectMember(
            organization_id=organization.id,
            project_id=project.id,
            user_id=manager_user.id,
            role="manager",
            added_by=manager_user.id,
        )
    )
    db_session.flush()

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(manager),
        json={"title": "Manager Delete Task"},
    )

    assert create_response.status_code == 201

    task_id = create_response.json()["id"]

    response = client.delete(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(manager),
    )

    assert response.status_code == 204


def test_missing_task_returns_404(
    client,
    db_session,
):
    admin = register_user(
        client,
        "missingtask@example.com",
        "Missing Task Admin",
    )
    create_organization_membership(
        db_session,
        "missingtask@example.com",
        "admin",
    )

    from uuid import uuid4

    response = client.get(
        f"/api/v1/projects/tasks/{uuid4()}",
        headers=auth_headers(admin),
    )

    assert response.status_code == 404


def test_assigned_employee_can_get_task_details(
    client,
    db_session,
):
    admin = register_user(
        client,
        "getassignedadmin@example.com",
        "Get Assigned Admin",
    )
    organization, admin_user = create_organization_membership(
        db_session,
        "getassignedadmin@example.com",
        "admin",
    )

    employee = register_user(
        client,
        "getassignedemployee@example.com",
        "Get Assigned Employee",
    )
    employee_user = db_session.scalar(
        select(User).where(User.email == "getassignedemployee@example.com")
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
        admin_user,
    )

    db_session.add(
        ProjectMember(
            organization_id=organization.id,
            project_id=project.id,
            user_id=employee_user.id,
            role="member",
            added_by=admin_user.id,
        )
    )
    db_session.flush()

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={
            "title": "Employee Visible Task",
            "assigned_to": str(employee_user.id),
        },
    )

    assert create_response.status_code == 201

    task_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(employee),
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Employee Visible Task"


def test_unassigned_employee_cannot_get_task_details(
    client,
    db_session,
):
    admin = register_user(
        client,
        "hiddenadmin@example.com",
        "Hidden Task Admin",
    )
    organization, admin_user = create_organization_membership(
        db_session,
        "hiddenadmin@example.com",
        "admin",
    )

    employee = register_user(
        client,
        "hiddenemployee@example.com",
        "Hidden Task Employee",
    )
    employee_user = db_session.scalar(
        select(User).where(User.email == "hiddenemployee@example.com")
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
        admin_user,
    )

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={"title": "Hidden Task"},
    )

    assert create_response.status_code == 201

    task_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(employee),
    )

    assert response.status_code == 404


def test_admin_cannot_create_task_in_archived_project(client, db_session):
    admin = register_user(client, "archivedtaskcreate@example.com", "Archived Task Admin")
    organization, admin_user = create_organization_membership(
        db_session, "archivedtaskcreate@example.com", "admin"
    )
    project = create_project_record(db_session, organization, admin_user)
    headers = auth_headers(admin)

    archive_response = client.post(
        f"/api/v1/projects/{project.id}/archive",
        headers=headers,
    )
    assert archive_response.status_code == 200

    response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=headers,
        json={"title": "Should not be created"},
    )

    assert response.status_code == 403
    assert db_session.scalar(select(Task).where(Task.project_id == project.id)) is None


def test_admin_cannot_update_task_in_archived_project(client, db_session):
    admin = register_user(client, "archivedtaskupdate@example.com", "Archived Update Admin")
    organization, admin_user = create_organization_membership(
        db_session, "archivedtaskupdate@example.com", "admin"
    )
    project = create_project_record(db_session, organization, admin_user)
    headers = auth_headers(admin)

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=headers,
        json={"title": "Original archived task"},
    )
    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    archive_response = client.post(
        f"/api/v1/projects/{project.id}/archive",
        headers=headers,
    )
    assert archive_response.status_code == 200

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=headers,
        json={"title": "Changed title"},
    )

    assert response.status_code == 403
    task = db_session.scalar(select(Task).where(Task.id == task_id))
    assert task.title == "Original archived task"


def test_admin_cannot_delete_task_in_archived_project(client, db_session):
    admin = register_user(client, "archivedtaskdelete@example.com", "Archived Delete Admin")
    organization, admin_user = create_organization_membership(
        db_session, "archivedtaskdelete@example.com", "admin"
    )
    project = create_project_record(db_session, organization, admin_user)
    headers = auth_headers(admin)

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=headers,
        json={"title": "Task that must remain"},
    )
    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    archive_response = client.post(
        f"/api/v1/projects/{project.id}/archive",
        headers=headers,
    )
    assert archive_response.status_code == 200

    response = client.delete(
        f"/api/v1/projects/tasks/{task_id}",
        headers=headers,
    )

    assert response.status_code == 403
    assert db_session.scalar(select(Task).where(Task.id == task_id)) is not None


def test_employee_cannot_update_non_status_fields(client, db_session):
    admin = register_user(client, "taskfieldadmin@example.com", "Task Field Admin")
    organization, admin_user = create_organization_membership(
        db_session, "taskfieldadmin@example.com", "admin"
    )
    project = create_project_record(db_session, organization, admin_user)

    employee = register_user(client, "taskfieldemployee@example.com", "Task Field Employee")
    employee_user = db_session.scalar(
        select(User).where(User.email == "taskfieldemployee@example.com")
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

    db_session.add(
        ProjectMember(
            organization_id=organization.id,
            project_id=project.id,
            user_id=employee_user.id,
            role="member",
            added_by=admin_user.id,
        )
    )
    db_session.flush()

    create_response = client.post(
        f"/api/v1/projects/{project.id}/tasks",
        headers=auth_headers(admin),
        json={
            "title": "Original employee task",
            "assigned_to": str(employee_user.id),
        },
    )
    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/projects/tasks/{task_id}",
        headers=auth_headers(employee),
        json={"title": "Unauthorized title change"},
    )

    assert response.status_code == 403
    task = db_session.scalar(select(Task).where(Task.id == task_id))
    assert task.title == "Original employee task"
