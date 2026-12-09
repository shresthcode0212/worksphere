from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from worksphere.db.dependencies import get_db
from worksphere.models.organization_membership import OrganizationMembership
from worksphere.schemas.audit_log import AuditLogResponse
from worksphere.security.dependencies import get_active_organization_membership
from worksphere.services.audit_logs import list_organization_audit_logs

router = APIRouter(prefix="/activity", tags=["Activity"])


@router.get(
    "",
    response_model=list[AuditLogResponse],
)
def list_activity_endpoint(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    return list_organization_audit_logs(
        db,
        membership.organization_id,
        limit,
    )
