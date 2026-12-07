"""Shared test data factories for the registry test suite."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone

from django.contrib.auth.models import Group, Permission

from registry.models import Lease, LeaseStatus, Owner, Payment, Plot, PlotStatus

PASSWORD = "StrongPass-2026"


def make_owner(index=1, **kwargs):
    defaults = {
        "full_name": f"Тестовый владелец {index}",
        "phone": f"+7 900 000-00-{index:02d}",
        "email": f"owner{index}@example.org",
    }
    defaults.update(kwargs)
    return Owner.objects.create(**defaults)


def make_user(username="owner1", password=PASSWORD, staff=False, with_owner=True, **kwargs):
    """User account with the owner profile of the registry (PR14)."""
    User = get_user_model()
    defaults = {
        "email": f"{username}@example.org",
        "display_name": f"Пользователь {username}",
        "phone": "+7 900 111-22-33",
        "is_staff": staff,
    }
    defaults.update(kwargs)
    user = User.objects.create_user(username=username, password=password, **defaults)
    if with_owner:
        Owner.objects.create(
            user=user,
            full_name=defaults["display_name"],
            phone=defaults["phone"],
            email=defaults["email"],
        )
    return user


def make_staff(username="staff", **kwargs):
    """Staff account used to edit the registry data."""
    return make_user(username=username, staff=True, with_owner=False, **kwargs)


def add_to_staff_group(user):
    """Add the user to the «Реестр» group with the registry permissions."""
    group, _ = Group.objects.get_or_create(name="Реестр")
    codenames = ["view_plot", "change_plot", "can_release_plot", "view_lease"]
    group.permissions.set(
        Permission.objects.filter(content_type__app_label="registry", codename__in=codenames)
    )
    user.groups.add(group)
    return group


def make_plot(index=1, owner=None, status=PlotStatus.FREE, **kwargs):
    defaults = {
        "plot_number": str(index),
        "area_sqm": Decimal("600.00"),
        "status": status,
        "owner": owner,
        "debt": Decimal("0.00"),
    }
    defaults.update(kwargs)
    return Plot.objects.create(**defaults)


def make_payment(owner, amount="4500.00", status="posted", **kwargs):
    defaults = {
        "owner": owner,
        "amount": Decimal(amount),
        "payment_date": timezone.localdate() - timedelta(days=10),
        "description": "Членский взнос",
        "status": status,
    }
    defaults.update(kwargs)
    return Payment.objects.create(**defaults)


def make_lease(plot, owner, status=LeaseStatus.ACTIVE, start=None, end=None, **kwargs):
    start = start or timezone.localdate() + timedelta(days=1)
    end = end or start + timedelta(days=30)
    return Lease.objects.create(
        plot=plot,
        owner=owner,
        start_date=start,
        end_date=end,
        status=status,
        **kwargs,
    )
