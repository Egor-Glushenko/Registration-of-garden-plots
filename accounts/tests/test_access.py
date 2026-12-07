"""Access control tests of the user subsystem (PR15)."""
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse

from registry.tests.factories import add_to_staff_group, make_staff

pytestmark = pytest.mark.django_db
User = get_user_model()

PUBLIC_PAGES = [
    "/",
    "/registry/plots/",
    "/registry/owners/",
    "/registry/payments/",
    "/registry/statistics/",
]

LOGIN_REQUIRED_PAGES = [
    "/registry/leases/",
    "/registry/leases/add/",
    "/accounts/profile/",
    "/accounts/password/change/",
]


@pytest.mark.parametrize("url", PUBLIC_PAGES)
def test_public_pages_are_open_for_anonymous(client, plot, url):
    assert client.get(url).status_code == 200


@pytest.mark.parametrize("url", LOGIN_REQUIRED_PAGES)
def test_login_required_pages_redirect_anonymous(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert reverse("accounts:login") in response["Location"]
    assert f"next={url}" in response["Location"]


def test_staff_only_pages_reject_regular_user(logged_client):
    for url in ("/registry/plots/add/", "/registry/owners/add/", "/registry/payments/add/"):
        assert logged_client.get(url).status_code == 403


def test_staff_can_open_registry_forms(staff_client):
    for url in ("/registry/plots/add/", "/registry/owners/add/", "/registry/payments/add/"):
        assert staff_client.get(url).status_code == 200


def test_custom_permission_exists():
    permission = Permission.objects.get(codename="can_release_plot")
    assert permission.name == "Может освобождать участки"
    assert permission.content_type.app_label == "registry"


def test_staff_group_has_expected_permissions(db):
    staff = make_staff(username="group-staff")
    group = add_to_staff_group(staff)
    staff.refresh_from_db()

    assert group.name == "Реестр"
    assert staff.groups.filter(name="Реестр").exists()
    assert staff.has_perm("registry.can_release_plot")
    assert staff.has_perm("registry.view_plot")


def test_regular_user_has_no_registry_permissions(owner_user):
    assert owner_user.has_perm("registry.can_release_plot") is False
    assert owner_user.has_perm("registry.change_plot") is False


def test_permission_appears_in_admin_action(staff_client, staff_user, plot):
    """The action is visible for a user with can_release_plot only."""
    add_to_staff_group(staff_user)
    response = staff_client.get("/admin/registry/plot/")
    assert response.status_code == 200
    assert "mark_as_free" in response.content.decode()


def test_action_is_hidden_without_permission(client, plot):
    """A staff user with the view permission but without can_release_plot."""
    staff_without_permission = make_staff(username="simple-staff")
    staff_without_permission.user_permissions.add(
        Permission.objects.get(codename="view_plot")
    )
    client.force_login(staff_without_permission)
    response = client.get("/admin/registry/plot/")
    assert response.status_code == 200
    assert "mark_as_free" not in response.content.decode()
