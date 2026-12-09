from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from worksphere.models.organization_membership import OrganizationMembership
from worksphere.models.project import Project
from worksphere.models.project_member import ProjectMember
from worksphere.models.task import Task
from worksphere.schemas.task import TaskCreate, TaskUpdate
from worksphere.services.audit_logs import record_audit_log


def create_task(
    db: Session,
    project_id: UUID,
    data: TaskCreate,
    membership: OrganizationMembership,
) -> Task | None:
    """Create a task inside a project the user can manage."""

    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == membership.organization_id,
        )
    )

    if project is None:
        return None

    if project.status == "archived":
        raise PermissionError("Archived projects are read-only.")

    is_project_manager = (
        db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.organization_id == membership.organization_id,
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == membership.user_id,
                ProjectMember.role == "manager",
            )
        )
        is not None
    )

    if membership.role not in {"admin", "manager"} and not is_project_manager:
        raise PermissionError(
            "Only organization administrators, organization managers, "
            "or project managers can create tasks."
        )

    if data.assigned_to is not None:
        assignee = db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.organization_id == membership.organization_id,
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == data.assigned_to,
            )
        )

        if assignee is None:
            raise ValueError("The assignee must be a member of this project.")

    task = Task(
        organization_id=membership.organization_id,
        project_id=project_id,
        title=data.title,
        description=data.description,
        assigned_to=data.assigned_to,
        created_by=membership.user_id,
        priority=data.priority,
        due_date=data.due_date,
    )

    try:
        db.add(task)

        record_audit_log(
            db,
            membership,
            action="task.created",
            resource_type="task",
            resource_id=task.id,
            details={
                "task_title": task.title,
                "project_name": project.name,
            },
        )

        db.commit()
        db.refresh(task)
        return task

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "The task could not be created. Please verify its project and assignee."
        ) from None


def list_project_tasks(
    db: Session,
    project_id: UUID,
    membership: OrganizationMembership,
) -> list[Task] | None:
    """List tasks in a project visible to the current user."""

    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == membership.organization_id,
        )
    )

    if project is None:
        return None

    if membership.role == "employee":
        assigned_to_project = db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.organization_id == membership.organization_id,
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == membership.user_id,
            )
        )

        if assigned_to_project is None:
            raise PermissionError("You must be assigned to this project to view its tasks.")

    statement = (
        select(Task)
        .where(
            Task.organization_id == membership.organization_id,
            Task.project_id == project_id,
        )
        .order_by(Task.created_at.desc())
    )

    return list(db.scalars(statement).all())


def get_task(
    db: Session,
    task_id: UUID,
    membership: OrganizationMembership,
) -> Task | None:
    """Get a task visible to the current user."""

    task = db.scalar(
        select(Task).where(
            Task.id == task_id,
            Task.organization_id == membership.organization_id,
        )
    )

    if task is None:
        return None

    if membership.role == "employee":
        assigned_to_project = db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.organization_id == membership.organization_id,
                ProjectMember.project_id == task.project_id,
                ProjectMember.user_id == membership.user_id,
            )
        )

        if assigned_to_project is None:
            return None

    return task


def update_task(
    db: Session,
    task_id: UUID,
    data: TaskUpdate,
    membership: OrganizationMembership,
) -> Task | None:
    """Update a task according to organization and project permissions."""

    task = db.scalar(
        select(Task).where(
            Task.id == task_id,
            Task.organization_id == membership.organization_id,
        )
    )

    if task is None:
        return None

    project = db.scalar(
        select(Project).where(
            Project.id == task.project_id,
            Project.organization_id == membership.organization_id,
        )
    )

    if project is None:
        return None

    if project.status == "archived":
        raise PermissionError("Archived projects are read-only.")

    is_project_manager = (
        db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.organization_id == membership.organization_id,
                ProjectMember.project_id == task.project_id,
                ProjectMember.user_id == membership.user_id,
                ProjectMember.role == "manager",
            )
        )
        is not None
    )

    is_privileged = membership.role in {"admin", "manager"} or is_project_manager

    if not is_privileged and task.assigned_to != membership.user_id:
        raise PermissionError("You can only update tasks assigned to you.")

    update_data = data.model_dump(exclude_unset=True)
    previous_status = task.status

    if not is_privileged and set(update_data) != {"status"}:
        raise PermissionError("Employees can only update task status.")

    if "assigned_to" in update_data and update_data["assigned_to"] is not None:
        assignee = db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.organization_id == membership.organization_id,
                ProjectMember.project_id == task.project_id,
                ProjectMember.user_id == update_data["assigned_to"],
            )
        )

        if assignee is None:
            raise ValueError("The assignee must be a member of this project.")

    if "status" in update_data:
        if update_data["status"] == "completed":
            if task.status != "completed":
                task.completed_at = datetime.now(UTC)
        else:
            task.completed_at = None

    for field, value in update_data.items():
        setattr(task, field, value)

    try:
        action = (
            "task.completed"
            if previous_status != "completed" and task.status == "completed"
            else "task.updated"
        )

        record_audit_log(
            db,
            membership,
            action=action,
            resource_type="task",
            resource_id=task.id,
            details={
                "task_title": task.title,
                "changed_fields": list(update_data.keys()),
                "previous_status": previous_status,
                "new_status": task.status,
            },
        )

        db.commit()
        db.refresh(task)
        return task

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "The task could not be updated. Please verify the provided data."
        ) from None


def delete_task(
    db: Session,
    task_id: UUID,
    membership: OrganizationMembership,
) -> bool | None:
    """Delete a task if the user has permission."""

    task = db.scalar(
        select(Task).where(
            Task.id == task_id,
            Task.organization_id == membership.organization_id,
        )
    )

    if task is None:
        return None

    project = db.scalar(
        select(Project).where(
            Project.id == task.project_id,
            Project.organization_id == membership.organization_id,
        )
    )

    if project is None:
        return None

    if project.status == "archived":
        raise PermissionError("Archived projects are read-only.")

    is_project_manager = (
        db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.organization_id == membership.organization_id,
                ProjectMember.project_id == task.project_id,
                ProjectMember.user_id == membership.user_id,
                ProjectMember.role == "manager",
            )
        )
        is not None
    )

    if membership.role not in {"admin", "manager"} and not is_project_manager:
        raise PermissionError(
            "Only organization administrators, organization managers, "
            "or project managers can delete tasks."
        )

    record_audit_log(
        db,
        membership,
        action="task.deleted",
        resource_type="task",
        resource_id=task.id,
        details={
            "task_title": task.title,
            "project_name": project.name,
        },
    )

    db.delete(task)
    db.commit()

    return True
