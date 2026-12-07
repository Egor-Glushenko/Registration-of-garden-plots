"""Common pytest fixtures of the project (PR15).

The fixtures create the test users, plots and leases, so the tests do not repeat
the same setup code. Every fixture that touches the database requests the
pytest-django ``db`` fixture, therefore the data lives in the test database only.
"""
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from registry.models import Lease, LeaseStatus, Owner, Plot, PlotStatus

PASSWORD = "StrongPass-2026"


@pytest.fixture
def password():
    return PASSWORD


def _create_user(username, password, *, staff=False, display_name=None):
    user = get_user_model().objects.create_user(
        username=username,
        password=password,
        email=f"{username}@example.org",
        display_name=display_name or f"Пользователь {username}",
        phone="+7 900 111-22-33",
        is_staff=staff,
    )
    return user


@pytest.fixture
def owner_user(db, password):
    """Regular user with the owner profile of the registry."""
    user = _create_user("owner", password, display_name="Владелец Тестов")
    Owner.objects.create(
        user=user,
        full_name=user.display_name,
        phone=user.phone,
        email=user.email,
    )
    return user


@pytest.fixture
def second_user(db, password):
    """Second account without an owner profile (used for access checks)."""
    return _create_user("second", password)


@pytest.fixture
def staff_user(db, password):
    """Staff account that may edit the registry."""
    return _create_user("staff", password, staff=True, display_name="Сотрудник Реестра")


@pytest.fixture
def plot(db):
    """Free plot available for a lease."""
    return Plot.objects.create(
        plot_number="101",
        area_sqm=600,
        status=PlotStatus.FREE,
    )


@pytest.fixture
def plot_with_owner(db, owner_user):
    owner = owner_user.get_owner()
    return Plot.objects.create(
        plot_number="102",
        area_sqm=800,
        status=PlotStatus.OCCUPIED,
        owner=owner,
    )


@pytest.fixture
def active_lease(db, plot, owner_user):
    """Active lease of the free plot owned by ``owner_user``."""
    today = timezone.localdate()
    return Lease.objects.create(
        plot=plot,
        owner=owner_user.get_owner(),
        start_date=today + timedelta(days=1),
        end_date=today + timedelta(days=30),
        status=LeaseStatus.ACTIVE,
    )


@pytest.fixture
def logged_client(client, owner_user):
    """Test client authenticated as the regular user."""
    client.force_login(owner_user)
    return client


@pytest.fixture
def staff_client(client, staff_user):
    """Test client authenticated as the staff user."""
    client.force_login(staff_user)
    return client
