"""Domain operations of the registry (PR11, extended in PR14).

The functions keep the plot state in sync with the lease register: an active
lease marks the plot as leased, and the cancellation releases it again.
``get_or_create_owner`` and ``sync_owner_profile`` connect the user account with
the owner profile of the registry.
"""
from django.db import transaction

from .models import LeaseStatus, Owner, PlotStatus


@transaction.atomic
def save_lease(lease):
    """Save a lease and update the plot status accordingly."""
    lease.save()
    sync_plot_status(lease.plot)
    return lease


@transaction.atomic
def cancel_lease(lease):
    """Cancel a lease instead of deleting it and release the plot."""
    lease.cancel()
    sync_plot_status(lease.plot)
    return lease


@transaction.atomic
def cancel_payment(payment):
    """Cancel a payment keeping the financial history."""
    payment.cancel()
    return payment


def sync_plot_status(plot):
    """Recalculate the plot status from its active leases."""
    active_leases = plot.leases.filter(status=LeaseStatus.ACTIVE)
    if active_leases.exists():
        lease = active_leases.order_by("-start_date").first()
        changed = False
        if plot.status != PlotStatus.LEASED:
            plot.status = PlotStatus.LEASED
            changed = True
        if plot.owner_id is None and lease.owner_id:
            plot.owner = lease.owner
            changed = True
        if changed:
            plot.save(update_fields=["status", "owner", "updated_at"])
        return plot

    if plot.status == PlotStatus.LEASED:
        plot.status = PlotStatus.OCCUPIED if plot.owner_id else PlotStatus.FREE
        plot.save(update_fields=["status", "updated_at"])
    return plot


@transaction.atomic
def get_or_create_owner(user):
    """Owner profile of the user; created on registration or first lease."""
    owner = user.get_owner()
    if owner is not None:
        return owner
    full_name = (
        user.display_name.strip()
        or user.get_full_name().strip()
        or user.username
    )
    return Owner.objects.create(
        user=user,
        full_name=full_name,
        phone=user.phone or "—",
        email=user.email or "",
    )


@transaction.atomic
def sync_owner_profile(user):
    """Copy the edited profile fields into the owner record."""
    owner = user.get_owner()
    if owner is None:
        return None
    owner.full_name = user.display_name or owner.full_name
    owner.email = user.email or owner.email
    if user.phone:
        owner.phone = user.phone
    owner.save(update_fields=["full_name", "email", "phone", "updated_at"])
    return owner
