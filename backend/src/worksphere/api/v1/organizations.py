from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from worksphere.db.dependencies import get_db
from worksphere.models.user import User
from worksphere.schemas.organization import (
    ActiveOrganizationMembershipResponse,
    OrganizationCreate,
    OrganizationResponse,
)
from worksphere.security.dependencies import (
    get_active_organization_membership,
    get_current_user,
)
from worksphere.services.organizations import (
    create_organization,
    list_organizations,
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
