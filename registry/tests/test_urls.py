"""Route tests: every named route resolves to the expected address (PR15)."""
import pytest
from django.urls import reverse

from registry.models import Owner, Payment

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "name, kwargs, expected",
    [
        ("home:index", {}, "/"),
        ("registry:plots", {}, "/registry/plots/"),
        ("registry:plot_create", {}, "/registry/plots/add/"),
        ("registry:owners", {}, "/registry/owners/"),
        ("registry:owner_create", {}, "/registry/owners/add/"),
        ("registry:payments", {}, "/registry/payments/"),
        ("registry:payment_create", {}, "/registry/payments/add/"),
        ("registry:leases", {}, "/registry/leases/"),
        ("registry:lease_create", {}, "/registry/leases/add/"),
        ("registry:statistics", {}, "/registry/statistics/"),
        ("accounts:register", {}, "/accounts/register/"),
        ("accounts:register_done", {}, "/accounts/register/done/"),
        ("accounts:login", {}, "/accounts/login/"),
        ("accounts:logout", {}, "/accounts/logout/"),
        ("accounts:profile", {}, "/accounts/profile/"),
        ("accounts:password_change", {}, "/accounts/password/change/"),
        ("accounts:password_reset", {}, "/accounts/password/reset/"),
        ("admin:index", {}, "/admin/"),
    ],
)
def test_static_routes(name, kwargs, expected):
    assert reverse(name, kwargs=kwargs) == expected


def test_object_routes(plot, active_lease):
    owner = Owner.objects.first()
    payment = Payment.objects.create(owner=owner, amount=100, description="Взнос")

    assert reverse("registry:plot_detail", kwargs={"slug": plot.slug}) == f"/registry/plots/{plot.slug}/"
    assert reverse("registry:plot_update", kwargs={"slug": plot.slug}).endswith("/edit/")
    assert reverse("registry:plot_detail_legacy", kwargs={"plot_id": plot.pk}) == f"/registry/plots/id/{plot.pk}/"
    assert reverse("registry:owner_update", kwargs={"pk": owner.pk}) == f"/registry/owners/{owner.pk}/edit/"
    assert reverse("registry:payment_cancel", kwargs={"pk": payment.pk}).endswith("/cancel/")
    assert reverse("registry:lease_detail", kwargs={"pk": active_lease.pk}) == f"/registry/leases/{active_lease.pk}/"
    assert reverse("registry:lease_update", kwargs={"pk": active_lease.pk}).endswith("/edit/")
    assert reverse("registry:lease_cancel", kwargs={"pk": active_lease.pk}).endswith("/cancel/")


def test_plot_absolute_url_matches_route(plot):
    assert plot.get_absolute_url() == reverse("registry:plot_detail", kwargs={"slug": plot.slug})


def test_unknown_address_returns_404(client):
    assert client.get("/registry/plots/no-such-plot/").status_code == 404
    assert client.get("/no-such-page/").status_code == 404


def test_lease_pages_require_login_and_keep_next(client, active_lease):
    response = client.get(reverse("registry:lease_detail", kwargs={"pk": active_lease.pk}))
    assert response.status_code == 302
    assert "next=" in response["Location"]
