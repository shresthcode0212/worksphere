from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from worksphere.models.organization import Organization
from worksphere.models.organization_membership import OrganizationMembership
from worksphere.models.user import User
from worksphere.schemas.organization import OrganizationCreate


def create_organization(
    db: Session,
    data: OrganizationCreate,
    platform_admin: User,
) -> Organization:
    """Create an organization and assign its initial administrator."""

    if not platform_admin.is_platform_admin:
        raise PermissionError("Only platform administrators can create organizations.")

    admin_user = db.scalar(select(User).where(User.email == data.admin_email))

    if admin_user is None or not admin_user.is_active:
        raise LookupError("An active user with this email was not found.")

    if admin_user.id == platform_admin.id:
        raise ValueError("The initial organization administrator must be a different user.")

    existing_organization = db.scalar(select(Organization).where(Organization.slug == data.slug))

    if existing_organization:
        raise ValueError("An organization with this slug already exists.")

    existing_membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == admin_user.id,
            OrganizationMembership.status == "active",
        )
    )

    if existing_membership:
        raise ValueError("This user already belongs to an active organization.")

    organization = Organization(
        name=data.name,
        slug=data.slug,
        created_by=platform_admin.id,
    )

    try:
        db.add(organization)
        db.flush()

        membership = OrganizationMembership(
            organization_id=organization.id,
            user_id=admin_user.id,
            role="admin",
            status="active",
        )

        db.add(membership)
        db.commit()
        db.refresh(organization)

        return organization

    except IntegrityError:
        db.rollback()

        existing_organization = db.scalar(
            select(Organization).where(Organization.slug == data.slug)
        )

        if existing_organization:
            raise ValueError("An organization with this slug already exists.") from None

        existing_membership = db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.user_id == admin_user.id,
                OrganizationMembership.status == "active",
            )
        )

        if existing_membership:
            raise ValueError("This user already belongs to an active organization.") from None

        raise


def list_organizations(
    db: Session,
    platform_admin: User,
) -> list[Organization]:
    """Return all organizations for platform administrators."""

    if not platform_admin.is_platform_admin:
        raise PermissionError("Only platform administrators can view all organizations.")

    return list(
        db.scalars(
            select(Organization).order_by(
                Organization.created_at.desc(),
                Organization.id.desc(),
            )
        ).all()
    )
