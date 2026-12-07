from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from worksphere.db.dependencies import get_db
from worksphere.models.organization_membership import OrganizationMembership
from worksphere.schemas.project import (
    ProjectCreate,
    ProjectMemberCreate,
    ProjectMemberResponse,
    ProjectResponse,
    ProjectUpdate,
)
from worksphere.security.dependencies import (
    get_active_organization_membership,
)
from worksphere.services.projects import (
    add_project_member,
    archive_project,
    create_project,
    get_project,
    list_project_members,
    list_projects,
    remove_project_member,
    update_project,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_project_endpoint(
    data: ProjectCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    """Create a project inside the user's active organization."""

    try:
        return create_project(db, data, membership)

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=list[ProjectResponse],
)
def list_projects_endpoint(
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    """List projects visible to the user's active organization membership."""

    return list_projects(db, membership)


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
)
def get_project_endpoint(
    project_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    """Get a project visible to the user's active organization membership."""

    project = get_project(db, project_id, membership)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    return project


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
)
def update_project_endpoint(
    project_id: UUID,
    data: ProjectUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    """Update a project inside the user's active organization."""

    try:
        project = update_project(db, project_id, data, membership)

        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        return project

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post(
    "/{project_id}/archive",
    response_model=ProjectResponse,
)
def archive_project_endpoint(
    project_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    """Archive a project inside the user's active organization."""

    try:
        project = archive_project(db, project_id, membership)

        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        return project

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_project_member_endpoint(
    project_id: UUID,
    data: ProjectMemberCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    """Add a project member or assign a project manager."""

    try:
        project_member = add_project_member(db, project_id, data, membership)

        if project_member is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        return project_member

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/{project_id}/members",
    response_model=list[ProjectMemberResponse],
)
def list_project_members_endpoint(
    project_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    """List members of a project."""

    try:
        project_members = list_project_members(db, project_id, membership)

        if project_members is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        return project_members

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{project_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_project_member_endpoint(
    project_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    """Remove a member from a project."""

    try:
        result = remove_project_member(db, project_id, user_id, membership)

        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project member not found.",
            )

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
