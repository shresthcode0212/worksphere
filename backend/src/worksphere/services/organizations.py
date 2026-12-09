from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from worksphere.models.organization import Organization
from worksphere.models.organization_membership import OrganizationMembership
from worksphere.models.user import User
from worksphere.schemas.organization import (
    OrganizationCreate,
    OrganizationMemberCreate,
    OrganizationUpdate,
)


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


def search_eligible_organization_users(
    db: Session,
    membership: OrganizationMembership,
    query: str,
) -> list[dict]:
    """Search active users eligible to join the current organization."""

    if membership.role != "admin":
        raise PermissionError("Only organization administrators can search users.")

    search_term = query.strip()

    if len(search_term) < 2:
        return []

    search_pattern = f"%{search_term}%"

    users = db.execute(
        select(
            User.id.label("user_id"),
            User.full_name,
            User.email,
        )
        .where(
            User.is_active.is_(True),
            or_(
                func.lower(User.full_name).like(search_pattern.lower()),
                func.lower(User.email).like(search_pattern.lower()),
            ),
            ~select(OrganizationMembership.id)
            .where(
                OrganizationMembership.user_id == User.id,
                OrganizationMembership.status == "active",
            )
            .exists(),
        )
        .order_by(User.full_name)
        .limit(10)
    ).all()

    return [dict(user._mapping) for user in users]


def search_users_for_platform_assignment(
    db: Session,
    organization_id,
    platform_admin: User,
    query: str,
) -> list[dict]:
    """Search users eligible for platform-admin organization assignment."""

    if not platform_admin.is_platform_admin:
        raise PermissionError("Only platform administrators can search users.")

    organization = db.get(Organization, organization_id)

    if organization is None or not organization.is_active:
        raise LookupError("An active organization was not found.")

    search_term = query.strip()

    if len(search_term) < 2:
        return []

    search_pattern = f"%{search_term.lower()}%"

    users = db.execute(
        select(
            User.id.label("user_id"),
            User.full_name,
            User.email,
        )
        .where(
            User.is_active.is_(True),
            or_(
                func.lower(User.full_name).like(search_pattern),
                func.lower(User.email).like(search_pattern),
            ),
            ~select(OrganizationMembership.id)
            .where(
                OrganizationMembership.user_id == User.id,
                OrganizationMembership.status == "active",
            )
            .exists(),
            ~select(OrganizationMembership.id)
            .where(
                OrganizationMembership.user_id == User.id,
                OrganizationMembership.organization_id == organization_id,
            )
            .exists(),
        )
        .order_by(User.full_name)
        .limit(10)
    ).all()

    return [dict(user._mapping) for user in users]


def assign_organization_member_by_platform_admin(
    db: Session,
    organization_id,
    data: OrganizationMemberCreate,
    platform_admin: User,
) -> dict:
    """Assign an existing user as manager or employee."""

    if not platform_admin.is_platform_admin:
        raise PermissionError("Only platform administrators can assign members.")

    organization = db.get(Organization, organization_id)

    if organization is None or not organization.is_active:
        raise LookupError("An active organization was not found.")

    user = db.scalar(select(User).where(User.email == data.email))

    if user is None or not user.is_active:
        raise LookupError("An active user with this email was not found.")

    existing_membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == user.id,
        )
    )

    if existing_membership:
        raise ValueError("This user already has a membership in this organization.")

    active_membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.status == "active",
        )
    )

    if active_membership:
        raise ValueError("This user already belongs to an active organization.")

    new_membership = OrganizationMembership(
        organization_id=organization_id,
        user_id=user.id,
        role=data.role,
        status="active",
    )

    try:
        db.add(new_membership)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ValueError(
            "This user already belongs to an active organization or has a membership here."
        ) from None

    return {
        "user_id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": new_membership.role,
    }


def list_active_organization_members(
    db: Session,
    membership: OrganizationMembership,
) -> list[dict]:
    """List active users in the current organization for project management."""

    if membership.role not in {"admin", "manager"}:
        raise PermissionError("Only organization admins and managers can view members.")

    members = db.execute(
        select(
            User.id.label("user_id"),
            User.full_name,
            User.email,
            OrganizationMembership.role,
        )
        .join(OrganizationMembership, OrganizationMembership.user_id == User.id)
        .where(
            OrganizationMembership.organization_id == membership.organization_id,
            OrganizationMembership.status == "active",
            User.is_active.is_(True),
        )
        .order_by(User.full_name)
    ).all()

    return [dict(member._mapping) for member in members]


def add_organization_member(
    db: Session,
    membership: OrganizationMembership,
    data: OrganizationMemberCreate,
) -> dict:
    """Add an existing active user to the current organization."""

    if membership.role != "admin":
        raise PermissionError("Only organization administrators can add members.")

    user = db.scalar(select(User).where(User.email == data.email))

    if user is None or not user.is_active:
        raise LookupError("An active user with this email was not found.")

    existing_membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == membership.organization_id,
            OrganizationMembership.user_id == user.id,
        )
    )

    if existing_membership:
        raise ValueError("This user already has a membership in this organization.")

    active_membership = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.status == "active",
        )
    )

    if active_membership:
        raise ValueError("This user already belongs to an active organization.")

    new_membership = OrganizationMembership(
        organization_id=membership.organization_id,
        user_id=user.id,
        role=data.role,
        status="active",
    )

    try:
        db.add(new_membership)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ValueError(
            "This user already belongs to an active organization or has a membership here."
        ) from None

    return {
        "user_id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": new_membership.role,
    }


def get_organization(
    db: Session,
    organization_id,
    platform_admin: User,
) -> Organization | None:
    """Get an organization by ID for platform administrators."""

    if not platform_admin.is_platform_admin:
        raise PermissionError("Only platform administrators can view organization details.")

    return db.scalar(select(Organization).where(Organization.id == organization_id))


def update_organization(
    db: Session,
    organization_id,
    data: OrganizationUpdate,
    platform_admin: User,
) -> Organization | None:
    """Update organization details for platform administrators."""

    if not platform_admin.is_platform_admin:
        raise PermissionError("Only platform administrators can update organizations.")

    organization = db.get(Organization, organization_id)

    if organization is None:
        return None

    update_data = data.model_dump(exclude_unset=True)

    if "slug" in update_data:
        existing = db.scalar(
            select(Organization).where(
                Organization.slug == update_data["slug"],
                Organization.id != organization_id,
            )
        )

        if existing is not None:
            raise ValueError("An organization with this slug already exists.")

    for field, value in update_data.items():
        setattr(organization, field, value)

    try:
        db.commit()
        db.refresh(organization)
        return organization

    except IntegrityError:
        db.rollback()
        raise ValueError("An organization with this slug already exists.") from None


def set_organization_active(
    db: Session,
    organization_id,
    is_active: bool,
    platform_admin: User,
) -> Organization | None:
    """Activate or deactivate an organization without changing memberships."""

    if not platform_admin.is_platform_admin:
        raise PermissionError("Only platform administrators can change organization status.")

    organization = db.get(Organization, organization_id)

    if organization is None:
        return None

    organization.is_active = is_active

    db.commit()
    db.refresh(organization)

    return organization
