from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from worksphere.models.organization_membership import OrganizationMembership
from worksphere.models.project import Project
from worksphere.models.project_member import ProjectMember
from worksphere.models.task import Task
from worksphere.models.user import User
from worksphere.schemas.project import (
    ProjectCreate,
    ProjectMemberCreate,
    ProjectUpdate,
)
from worksphere.services.audit_logs import record_audit_log


def create_project(
    db: Session,
    data: ProjectCreate,
    membership: OrganizationMembership,
) -> Project:
    """Create a project inside the user's active organization."""

    if membership.role not in {"admin", "manager"}:
        raise PermissionError("Only organization administrators and managers can create projects.")

    organization_id = membership.organization_id
    user_id = membership.user_id

    existing_project = db.scalar(
        select(Project).where(
            Project.organization_id == organization_id,
            Project.slug == data.slug,
        )
    )

    if existing_project:
        raise ValueError("A project with this slug already exists.")

    project = Project(
        organization_id=organization_id,
        name=data.name,
        slug=data.slug,
        description=data.description,
        created_by=user_id,
    )

    try:
        db.add(project)

        record_audit_log(
            db,
            membership,
            action="project.created",
            resource_type="project",
            resource_id=project.id,
            details={
                "project_name": project.name,
            },
        )

        db.commit()
        db.refresh(project)

        return project

    except IntegrityError:
        db.rollback()

        existing_project = db.scalar(
            select(Project).where(
                Project.organization_id == organization_id,
                Project.slug == data.slug,
            )
        )

        if existing_project:
            raise ValueError("A project with this slug already exists.") from None

        raise


def list_projects(
    db: Session,
    membership: OrganizationMembership,
) -> list[Project]:
    """List projects visible to the user's active organization membership."""

    statement = select(Project).where(Project.organization_id == membership.organization_id)

    if membership.role == "employee":
        assigned_to_user = (
            select(ProjectMember.id)
            .where(
                ProjectMember.organization_id == membership.organization_id,
                ProjectMember.user_id == membership.user_id,
                ProjectMember.project_id == Project.id,
            )
            .exists()
        )

        statement = statement.where(assigned_to_user)

    statement = statement.order_by(Project.created_at.desc())

    return list(db.scalars(statement).all())


def get_project(
    db: Session,
    project_id: UUID,
    membership: OrganizationMembership,
) -> Project | None:
    """Get a project visible to the user's active organization membership."""

    statement = select(Project).where(
        Project.id == project_id,
        Project.organization_id == membership.organization_id,
    )

    if membership.role == "employee":
        assigned_to_user = (
            select(ProjectMember.id)
            .where(
                ProjectMember.organization_id == membership.organization_id,
                ProjectMember.user_id == membership.user_id,
                ProjectMember.project_id == Project.id,
            )
            .exists()
        )

        statement = statement.where(assigned_to_user)

    return db.scalar(statement)


def update_project(
    db: Session,
    project_id: UUID,
    data: ProjectUpdate,
    membership: OrganizationMembership,
) -> Project | None:
    """Update a project within the user's active organization."""

    if membership.role not in {"admin", "manager"}:
        raise PermissionError("Only organization administrators and managers can update projects.")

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

    update_data = data.model_dump(exclude_unset=True)

    if "slug" in update_data:
        existing_project = db.scalar(
            select(Project).where(
                Project.organization_id == membership.organization_id,
                Project.slug == update_data["slug"],
                Project.id != project_id,
            )
        )

        if existing_project:
            raise ValueError("A project with this slug already exists.")

    for field, value in update_data.items():
        setattr(project, field, value)

    try:
        if update_data:
            record_audit_log(
                db,
                membership,
                action="project.updated",
                resource_type="project",
                resource_id=project.id,
                details={
                    "project_name": project.name,
                    "changed_fields": list(update_data.keys()),
                },
            )

        db.commit()
        db.refresh(project)

        return project

    except IntegrityError:
        db.rollback()

        if "slug" in update_data:
            existing_project = db.scalar(
                select(Project).where(
                    Project.organization_id == membership.organization_id,
                    Project.slug == update_data["slug"],
                    Project.id != project_id,
                )
            )

            if existing_project:
                raise ValueError("A project with this slug already exists.") from None

        raise


def archive_project(
    db: Session,
    project_id: UUID,
    membership: OrganizationMembership,
) -> Project | None:
    """Archive a project inside the user's active organization."""

    if membership.role not in {"admin", "manager"}:
        raise PermissionError("Only organization administrators and managers can archive projects.")

    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == membership.organization_id,
        )
    )

    if project is None:
        return None

    if project.status == "archived":
        return project

    project.status = "archived"

    record_audit_log(
        db,
        membership,
        action="project.archived",
        resource_type="project",
        resource_id=project.id,
        details={
            "project_name": project.name,
        },
    )

    db.commit()
    db.refresh(project)

    return project


def add_project_member(
    db: Session,
    project_id: UUID,
    data: ProjectMemberCreate,
    membership: OrganizationMembership,
) -> ProjectMember | None:
    """Add a member or assign a project manager."""

    if membership.role not in {"admin", "manager"}:
        raise PermissionError(
            "Only organization administrators and managers can manage project members."
        )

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

    target_membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == membership.organization_id,
            OrganizationMembership.user_id == data.user_id,
            OrganizationMembership.status == "active",
        )
    )

    if target_membership is None:
        raise ValueError("The user must have an active membership in this organization.")

    existing_member = db.scalar(
        select(ProjectMember).where(
            ProjectMember.organization_id == membership.organization_id,
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == data.user_id,
        )
    )

    if data.role == "member" and existing_member is not None:
        raise ValueError("This user is already a project member.")

    try:
        if data.role == "manager":
            current_manager = db.scalar(
                select(ProjectMember).where(
                    ProjectMember.organization_id == membership.organization_id,
                    ProjectMember.project_id == project_id,
                    ProjectMember.role == "manager",
                )
            )

            if current_manager is not None and current_manager.user_id == data.user_id:
                return _project_member_response(db, current_manager)

            if current_manager is not None:
                assigned_task = db.scalar(
                    select(Task.id)
                    .where(
                        Task.organization_id == membership.organization_id,
                        Task.project_id == project_id,
                        Task.assigned_to == current_manager.user_id,
                    )
                    .limit(1)
                )

                if assigned_task is not None:
                    raise ValueError(
                        "Cannot replace a project manager who has assigned tasks. "
                        "Reassign or unassign their tasks first."
                    )

                db.delete(current_manager)
                db.flush()

            if existing_member is not None:
                existing_member.role = "manager"
                project_member = existing_member
            else:
                project_member = ProjectMember(
                    organization_id=membership.organization_id,
                    project_id=project_id,
                    user_id=data.user_id,
                    role="manager",
                    added_by=membership.user_id,
                )
                db.add(project_member)

            action = "project.manager_assigned"

        else:
            project_member = ProjectMember(
                organization_id=membership.organization_id,
                project_id=project_id,
                user_id=data.user_id,
                role="member",
                added_by=membership.user_id,
            )
            db.add(project_member)

            action = "project.member_added"

        record_audit_log(
            db,
            membership,
            action=action,
            resource_type="project",
            resource_id=project.id,
            details={
                "project_name": project.name,
                "target_user_id": str(data.user_id),
                "target_role": data.role,
            },
        )

        db.commit()
        db.refresh(project_member)

        return _project_member_response(db, project_member)

    except IntegrityError:
        db.rollback()
        raise ValueError("The project membership could not be created. Please try again.") from None


def _project_member_response(
    db: Session,
    project_member: ProjectMember,
) -> dict:
    user = db.get(User, project_member.user_id)

    if user is None:
        raise RuntimeError("Project member user could not be found.")

    return {
        "id": project_member.id,
        "organization_id": project_member.organization_id,
        "project_id": project_member.project_id,
        "user_id": project_member.user_id,
        "full_name": user.full_name,
        "email": user.email,
        "role": project_member.role,
        "added_by": project_member.added_by,
        "created_at": project_member.created_at,
    }


def list_project_members(
    db: Session,
    project_id: UUID,
    membership: OrganizationMembership,
) -> list[dict] | None:
    """List project members with their user details."""

    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == membership.organization_id,
        )
    )

    if project is None:
        return None

    if membership.role == "employee":
        assigned = db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.organization_id == membership.organization_id,
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == membership.user_id,
            )
        )

        if assigned is None:
            raise PermissionError("You must be assigned to this project to view its members.")

    rows = db.execute(
        select(ProjectMember, User.full_name, User.email)
        .join(User, User.id == ProjectMember.user_id)
        .where(
            ProjectMember.organization_id == membership.organization_id,
            ProjectMember.project_id == project_id,
        )
        .order_by(ProjectMember.created_at.asc())
    ).all()

    return [
        {
            "id": member.id,
            "organization_id": member.organization_id,
            "project_id": member.project_id,
            "user_id": member.user_id,
            "full_name": full_name,
            "email": email,
            "role": member.role,
            "added_by": member.added_by,
            "created_at": member.created_at,
        }
        for member, full_name, email in rows
    ]


def remove_project_member(
    db: Session,
    project_id: UUID,
    user_id: UUID,
    membership: OrganizationMembership,
) -> bool | None:
    """Remove a member from a project."""

    if membership.role not in {"admin", "manager"}:
        raise PermissionError(
            "Only organization administrators and managers can manage project members."
        )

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

    project_member = db.scalar(
        select(ProjectMember).where(
            ProjectMember.organization_id == membership.organization_id,
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )

    if project_member is None:
        return False

    assigned_task = db.scalar(
        select(Task.id)
        .where(
            Task.organization_id == membership.organization_id,
            Task.project_id == project_id,
            Task.assigned_to == user_id,
        )
        .limit(1)
    )

    if assigned_task is not None:
        raise ValueError(
            "Cannot remove a project member who has assigned tasks. "
            "Reassign or unassign their tasks first."
        )

    record_audit_log(
        db,
        membership,
        action="project.member_removed",
        resource_type="project",
        resource_id=project.id,
        details={
            "project_name": project.name,
            "target_user_id": str(user_id),
            "target_role": project_member.role,
        },
    )

    db.delete(project_member)
    db.commit()

    return True
