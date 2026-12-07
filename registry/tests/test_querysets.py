"""Tests of the managers and QuerySet methods (PR15)."""
from datetime import timedelta

import pytest
from django.utils import timezone

from registry.models import Lease, LeaseStatus, Payment, PaymentStatus, Plot, PlotStatus

pytestmark = pytest.mark.django_db


def test_plot_free_queryset_returns_only_free_plots(plot):
    Plot.objects.create(plot_number="103", area_sqm=500, status=PlotStatus.OCCUPIED)
    assert list(Plot.objects.free()) == [plot]


def test_plot_search_by_number_and_owner(plot_with_owner, owner_user):
    Plot.objects.create(plot_number="777", area_sqm=400, status=PlotStatus.FREE)
    assert Plot.objects.search("102").count() == 1
    assert Plot.objects.search("Владелец Тестов").count() == 1
    assert Plot.objects.search("").count() == 2


def test_plot_of_status_ignores_unknown_value(plot):
    assert Plot.objects.of_status("unknown").count() == 1
    assert Plot.objects.of_status(PlotStatus.FREE).count() == 1
    assert Plot.objects.of_status(PlotStatus.DISPUTED).count() == 0


def test_plot_with_counters_annotates_related_objects(plot, active_lease):
    annotated = Plot.objects.with_counters().get(pk=plot.pk)
    assert annotated.lease_count == 1


def test_owner_with_totals_aggregates_plots(plot_with_owner, owner_user):
    owner = plot_with_owner.owner
    totals = type(owner).objects.with_totals().get(pk=owner.pk)
    assert totals.plot_count >= 1
    assert totals.total_debt >= 0
    assert totals.paid_total is None or totals.paid_total >= 0


def test_lease_active_excludes_cancelled_and_completed(plot, owner_user):
    owner = owner_user.get_owner()
    today = timezone.localdate()
    Lease.objects.create(plot=plot, owner=owner, start_date=today, end_date=today,
                         status=LeaseStatus.CANCELLED)
    active = Lease.objects.create(plot=plot, owner=owner, start_date=today,
                                  end_date=today, status=LeaseStatus.ACTIVE)
    assert list(Lease.objects.active()) == [active]


def test_lease_overlapping_finds_intersection(plot, owner_user):
    owner = owner_user.get_owner()
    today = timezone.localdate()
    Lease.objects.create(plot=plot, owner=owner, start_date=today,
                         end_date=today + timedelta(days=9), status=LeaseStatus.ACTIVE)

    assert Lease.objects.overlapping(plot, today + timedelta(days=5),
                                     today + timedelta(days=15)).exists()
    assert not Lease.objects.overlapping(plot, today + timedelta(days=20),
                                         today + timedelta(days=25)).exists()


def test_lease_overlapping_excludes_the_edited_record(active_lease):
    assert Lease.objects.overlapping(
        active_lease.plot, active_lease.start_date, active_lease.end_date,
        exclude_pk=active_lease.pk,
    ).exists() is False


def test_lease_for_plot_and_with_related(plot, active_lease):
    assert list(Lease.objects.for_plot(plot)) == [active_lease]
    assert Lease.objects.with_related().get(pk=active_lease.pk).plot == plot


def test_payment_posted_and_cancelled(owner_user):
    owner = owner_user.get_owner()
    today = timezone.localdate()
    posted = Payment.objects.create(owner=owner, amount=100, description="Взнос",
                                    payment_date=today)
    cancelled = Payment.objects.create(owner=owner, amount=200, description="Отмена",
                                       payment_date=today, status=PaymentStatus.CANCELLED)

    assert list(Payment.objects.posted()) == [posted]
    assert list(Payment.objects.cancelled()) == [cancelled]


def test_payment_cancel_keeps_the_record(owner_user):
    owner = owner_user.get_owner()
    payment = Payment.objects.create(owner=owner, amount=100, description="Взнос",
                                     payment_date=timezone.localdate())
    payment.cancel()
    payment.refresh_from_db()
    assert payment.status == PaymentStatus.CANCELLED
    assert Payment.objects.filter(pk=payment.pk).exists()
