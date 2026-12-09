from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from worksphere.models.audit_log import AuditLog
from worksphere.models.organization_membership import OrganizationMembership
from worksphere.models.user import User


def record_audit_log(
    db: Session,
    membership: OrganizationMembership,
    action: str,
    resource_type: str,
    resource_id: UUID | None,
    details: dict | None = None,
) -> None:
    """Add an audit event to the current database transaction."""

    audit_log = AuditLog(
        organization_id=membership.organization_id,
        actor_id=membership.user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
    )

    db.add(audit_log)


def list_organization_audit_logs(
    db: Session,
    organization_id: UUID,
    limit: int = 20,
) -> list[dict]:
    """Return recent activity belonging to one organization."""

    statement = (
        select(AuditLog, User.full_name)
        .outerjoin(User, User.id == AuditLog.actor_id)
        .where(AuditLog.organization_id == organization_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        {
            "id": audit_log.id,
            "actor_id": audit_log.actor_id,
            "actor_name": actor_name or "Unknown user",
            "action": audit_log.action,
            "resource_type": audit_log.resource_type,
            "resource_id": audit_log.resource_id,
            "details": audit_log.details,
            "created_at": audit_log.created_at,
        }
        for audit_log, actor_name in rows
    ]
