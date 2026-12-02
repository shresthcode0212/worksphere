import pytest
from sqlalchemy import select

from worksphere.models.organization import Organization
from worksphere.models.organization_membership import OrganizationMembership
from worksphere.models.user import User
from worksphere.schemas.organization import OrganizationCreate
from worksphere.security.passwords import hash_password
from worksphere.services.organizations import (
    create_organization,
    list_organizations,
)


def create_test_user(
    db_session,
    email,
    is_platform_admin=False,
    is_active=True,
):
    user = User(
        email=email,
        password_hash=hash_password("StrongPassword123!"),
        full_name="Test User",
        is_platform_admin=is_platform_admin,
        is_active=is_active,
    )
    db_session.add(user)
    db_session.flush()
    return user


def test_platform_admin_creates_organization_successfully(db_session):
    platform_admin = create_test_user(
        db_session,
        "platform@example.com",
        is_platform_admin=True,
    )

    organization_admin = create_test_user(
        db_session,
        "orgadmin@example.com",
    )

    data = OrganizationCreate(
        name="FC Kolhan",
        slug="fc-kolhan",
        admin_email="orgadmin@example.com",
    )

    organization = create_organization(
        db_session,
        data,
        platform_admin,
    )

    membership = db_session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization.id,
            OrganizationMembership.user_id == organization_admin.id,
        )
    )

    assert organization.name == "FC Kolhan"
    assert organization.slug == "fc-kolhan"
    assert organization.created_by == platform_admin.id

    assert membership is not None
    assert membership.role == "admin"
    assert membership.status == "active"

    assert (
        db_session.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.user_id == platform_admin.id
            )
        )
        is None
    )


def test_non_platform_admin_cannot_create_organization(db_session):
    normal_user = create_test_user(
        db_session,
        "normal@example.com",
    )

    create_test_user(
        db_session,
        "admin@example.com",
    )

    data = OrganizationCreate(
        name="Test Organization",
        slug="test-organization",
        admin_email="admin@example.com",
    )

    with pytest.raises(PermissionError):
        create_organization(db_session, data, normal_user)

    assert (
        db_session.scalar(select(Organization).where(Organization.slug == "test-organization"))
        is None
    )


def test_unknown_organization_admin_is_rejected(db_session):
    platform_admin = create_test_user(
        db_session,
        "platform2@example.com",
        is_platform_admin=True,
    )

    data = OrganizationCreate(
        name="Test Organization",
        slug="unknown-admin-org",
        admin_email="missing@example.com",
    )

    with pytest.raises(LookupError):
        create_organization(db_session, data, platform_admin)

    assert (
        db_session.scalar(select(Organization).where(Organization.slug == "unknown-admin-org"))
        is None
    )


def test_inactive_organization_admin_is_rejected(db_session):
    platform_admin = create_test_user(
        db_session,
        "platform3@example.com",
        is_platform_admin=True,
    )

    inactive_user = create_test_user(
        db_session,
        "inactive@example.com",
        is_active=False,
    )

    data = OrganizationCreate(
        name="Test Organization",
        slug="inactive-admin-org",
        admin_email=inactive_user.email,
    )

    with pytest.raises(LookupError):
        create_organization(db_session, data, platform_admin)

    assert (
        db_session.scalar(select(Organization).where(Organization.slug == "inactive-admin-org"))
        is None
    )


def test_user_with_active_membership_cannot_be_assigned_again(db_session):
    platform_admin = create_test_user(
        db_session,
        "platform4@example.com",
        is_platform_admin=True,
    )

    organization_admin = create_test_user(
        db_session,
        "existing@example.com",
    )

    existing_organization = Organization(
        name="Existing Organization",
        slug="existing-organization",
        created_by=platform_admin.id,
    )
    db_session.add(existing_organization)
    db_session.flush()

    existing_membership = OrganizationMembership(
        organization_id=existing_organization.id,
        user_id=organization_admin.id,
        role="admin",
        status="active",
    )
    db_session.add(existing_membership)
    db_session.flush()

    data = OrganizationCreate(
        name="New Organization",
        slug="new-organization",
        admin_email=organization_admin.email,
    )

    with pytest.raises(ValueError, match="already belongs"):
        create_organization(db_session, data, platform_admin)

    assert (
        db_session.scalar(select(Organization).where(Organization.slug == "new-organization"))
        is None
    )


def test_duplicate_organization_slug_is_rejected(db_session):
    platform_admin = create_test_user(
        db_session,
        "platform5@example.com",
        is_platform_admin=True,
    )

    organization_admin = create_test_user(
        db_session,
        "newadmin@example.com",
    )

    existing_organization = Organization(
        name="Existing Organization",
        slug="duplicate-slug",
        created_by=platform_admin.id,
    )
    db_session.add(existing_organization)
    db_session.flush()

    data = OrganizationCreate(
        name="Another Organization",
        slug="duplicate-slug",
        admin_email=organization_admin.email,
    )

    with pytest.raises(ValueError, match="slug already exists"):
        create_organization(db_session, data, platform_admin)

    assert (
        db_session.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.user_id == organization_admin.id
            )
        )
        is None
    )


def test_platform_admin_lists_all_organizations(db_session):
    platform_admin = create_test_user(
        db_session,
        "list-admin@example.com",
        is_platform_admin=True,
    )

    first = Organization(
        name="First Organization",
        slug="first-organization",
        created_by=platform_admin.id,
    )
    second = Organization(
        name="Second Organization",
        slug="second-organization",
        created_by=platform_admin.id,
    )

    db_session.add_all([first, second])
    db_session.flush()

    organizations = list_organizations(db_session, platform_admin)

    assert len(organizations) == 2
    assert {org.slug for org in organizations} == {
        "first-organization",
        "second-organization",
    }


def test_non_platform_admin_cannot_list_organizations(db_session):
    normal_user = create_test_user(
        db_session,
        "normal-list@example.com",
    )

    with pytest.raises(PermissionError):
        list_organizations(db_session, normal_user)


def test_platform_admin_gets_empty_organization_list(db_session):
    platform_admin = create_test_user(
        db_session,
        "empty-list-admin@example.com",
        is_platform_admin=True,
    )

    organizations = list_organizations(db_session, platform_admin)

    assert organizations == []
