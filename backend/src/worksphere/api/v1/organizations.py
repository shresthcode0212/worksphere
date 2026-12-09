from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from worksphere.db.dependencies import get_db
from worksphere.models.user import User
from worksphere.schemas.organization import (
    ActiveOrganizationMembershipResponse,
    EligibleOrganizationUserResponse,
    OrganizationCreate,
    OrganizationMemberCreate,
    OrganizationMemberResponse,
    OrganizationResponse,
    OrganizationStatusUpdate,
    OrganizationUpdate,
)
from worksphere.security.dependencies import (
    get_active_organization_membership,
    get_current_user,
)
from worksphere.services.organizations import (
    add_organization_member,
    assign_organization_member_by_platform_admin,
    create_organization,
    get_organization,
    list_active_organization_members,
    list_organizations,
    search_eligible_organization_users,
    search_users_for_platform_assignment,
    set_organization_active,
    update_organization,
)

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get("", response_model=list[OrganizationResponse])
def list_organizations_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all organizations for platform administrators."""

    try:
        return list_organizations(db, current_user)

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.post(
    "",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_organization_endpoint(
    data: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create an organization and assign its initial administrator."""

    try:
        return create_organization(db, data, current_user)

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/me/membership",
    response_model=ActiveOrganizationMembershipResponse,
)
def get_my_organization_membership(
    membership=Depends(get_active_organization_membership),
):
    """Return the current user's active organization membership."""

    return {
        "organization_id": membership.organization_id,
        "role": membership.role,
    }


@router.get(
    "/members",
    response_model=list[OrganizationMemberResponse],
)
def list_organization_members_endpoint(
    db: Session = Depends(get_db),
    membership=Depends(get_active_organization_membership),
):
    """List active members of the current organization."""

    try:
        return list_active_organization_members(db, membership)

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.post(
    "/members",
    response_model=OrganizationMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_organization_member_endpoint(
    data: OrganizationMemberCreate,
    db: Session = Depends(get_db),
    membership=Depends(get_active_organization_membership),
):
    """Add an existing user to the current organization."""

    try:
        return add_organization_member(db, membership, data)

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/members/search",
    response_model=list[EligibleOrganizationUserResponse],
)
def search_organization_users_endpoint(
    q: str,
    db: Session = Depends(get_db),
    membership=Depends(get_active_organization_membership),
):
    """Search active users eligible to join the current organization."""

    try:
        return search_eligible_organization_users(db, membership, q)

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.get(
    "/{organization_id}/members/search",
    response_model=list[EligibleOrganizationUserResponse],
)
def search_users_for_assignment_endpoint(
    organization_id: UUID,
    q: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Search eligible users for platform-admin assignment."""

    try:
        return search_users_for_platform_assignment(db, organization_id, current_user, q)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/{organization_id}/members",
    response_model=OrganizationMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def assign_organization_member_endpoint(
    organization_id: UUID,
    data: OrganizationMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Assign a manager or employee as platform administrator."""

    try:
        return assign_organization_member_by_platform_admin(db, organization_id, data, current_user)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get(
    "/{organization_id}",
    response_model=OrganizationResponse,
)
def get_organization_endpoint(
    organization_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get organization details for platform administrators."""

    try:
        organization = get_organization(db, organization_id, current_user)

        if organization is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found.",
            )

        return organization

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{organization_id}",
    response_model=OrganizationResponse,
)
def update_organization_endpoint(
    organization_id: UUID,
    data: OrganizationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update organization details for platform administrators."""

    try:
        organization = update_organization(
            db,
            organization_id,
            data,
            current_user,
        )

        if organization is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found.",
            )

        return organization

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


@router.patch(
    "/{organization_id}/status",
    response_model=OrganizationResponse,
)
def update_organization_status_endpoint(
    organization_id: UUID,
    data: OrganizationStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Activate or deactivate an organization."""

    try:
        organization = set_organization_active(
            db,
            organization_id,
            data.is_active,
            current_user,
        )

        if organization is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found.",
            )

        return organization

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
