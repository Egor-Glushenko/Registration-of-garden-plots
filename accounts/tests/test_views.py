"""Tests of registration, login, logout and the profile page (PR15)."""
import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.urls import reverse

from registry.models import Owner

User = get_user_model()

pytestmark = pytest.mark.django_db

STRONG_PASSWORD = "Str0ng-Pass-2026"


def register_payload(**overrides):
    data = {
        "username": "newgardener",
        "display_name": "Новый Садовод",
        "email": "new@example.org",
        "phone": "+7 916 000-11-22",
        "password1": STRONG_PASSWORD,
        "password2": STRONG_PASSWORD,
    }
    data.update(overrides)
    return data


def test_registration_page_is_available(client):
    response = client.get(reverse("accounts:register"))
    assert response.status_code == 200
    assert "Регистрация" in response.content.decode()


def test_registration_creates_user_and_owner_profile(client):
    response = client.post(reverse("accounts:register"), register_payload())
    assert response.status_code == 302
    assert response["Location"] == reverse("accounts:register_done")

    user = User.objects.get(username="newgardener")
    assert user.display_name == "Новый Садовод"
    owner = Owner.objects.get(user=user)
    assert owner.full_name == "Новый Садовод"
    assert owner.email == "new@example.org"


def test_registration_rejects_duplicate_email(client, owner_user):
    payload = register_payload(email=owner_user.email)
    response = client.post(reverse("accounts:register"), payload)
    assert response.status_code == 200
    assert "уже зарегистрирован" in response.content.decode()
    assert not User.objects.filter(username="newgardener").exists()


def test_registration_rejects_weak_password(client):
    payload = register_payload(password1="123", password2="123")
    response = client.post(reverse("accounts:register"), payload)
    assert response.status_code == 200
    assert not User.objects.filter(username="newgardener").exists()


def test_login_page_and_successful_login(client, owner_user, password):
    assert client.get(reverse("accounts:login")).status_code == 200
    response = client.post(
        reverse("accounts:login"),
        {"username": owner_user.username, "password": password},
    )
    assert response.status_code == 302
    assert response["Location"] == reverse("home:index")
    assert client.session["_auth_user_id"] == str(owner_user.pk)


def test_login_with_wrong_password_is_rejected(client, owner_user):
    response = client.post(
        reverse("accounts:login"),
        {"username": owner_user.username, "password": "wrong-password"},
    )
    assert response.status_code == 200
    assert "_auth_user_id" not in client.session


def test_login_redirects_to_requested_page(client, owner_user, password):
    target = reverse("registry:leases")
    response = client.post(
        f"{reverse('accounts:login')}?next={target}",
        {"username": owner_user.username, "password": password},
    )
    assert response.status_code == 302
    assert response["Location"] == target


def test_logout_requires_post(client, owner_user, password):
    client.force_login(owner_user)
    assert client.get(reverse("accounts:logout")).status_code == 405
    response = client.post(reverse("accounts:logout"))
    assert response.status_code == 302
    assert "_auth_user_id" not in client.session


def test_profile_page_shows_current_user(logged_client, owner_user):
    response = logged_client.get(reverse("accounts:profile"))
    assert response.status_code == 200
    assert owner_user.username in response.content.decode()


def test_profile_update_changes_display_name_and_owner(logged_client, owner_user):
    response = logged_client.post(reverse("accounts:profile"), {
        "username": owner_user.username,
        "display_name": "Обновлённое Имя",
        "email": "updated@example.org",
        "phone": "+7 900 777-66-55",
    })
    assert response.status_code == 302

    owner_user.refresh_from_db()
    assert owner_user.display_name == "Обновлённое Имя"
    owner = owner_user.get_owner()
    owner.refresh_from_db()
    assert owner.full_name == "Обновлённое Имя"
    assert owner.email == "updated@example.org"
    assert owner.phone == "+7 900 777-66-55"


def test_profile_login_cannot_be_changed(logged_client, owner_user):
    logged_client.post(reverse("accounts:profile"), {
        "username": "hacked-login",
        "display_name": "Имя",
        "email": owner_user.email,
        "phone": owner_user.phone,
    })
    owner_user.refresh_from_db()
    assert owner_user.username == "owner"


def test_profile_rejects_foreign_email(logged_client, second_user):
    response = logged_client.post(reverse("accounts:profile"), {
        "username": "owner",
        "display_name": "Имя",
        "email": second_user.email,
        "phone": "+7 900 111-22-33",
    })
    assert response.status_code == 200
    assert "уже занята" in response.content.decode()


def test_profile_requires_login(client):
    response = client.get(reverse("accounts:profile"))
    assert response.status_code == 302
    assert reverse("accounts:login") in response["Location"]


def test_password_change(logged_client, owner_user, password):
    response = logged_client.post(reverse("accounts:password_change"), {
        "old_password": password,
        "new_password1": STRONG_PASSWORD,
        "new_password2": STRONG_PASSWORD,
    })
    assert response.status_code == 302
    owner_user.refresh_from_db()
    assert owner_user.check_password(STRONG_PASSWORD)


def test_password_reset_sends_email_and_sets_new_password(client, owner_user):
    response = client.post(reverse("accounts:password_reset"), {"email": owner_user.email})
    assert response.status_code == 302
    assert len(mail.outbox) == 1
    letter = mail.outbox[0]
    assert owner_user.email in letter.to
    assert "password/reset/" in letter.body

    # The first link in the letter opens the confirmation form, which then
    # redirects to the URL with the "set-password" token.
    link = next(line.strip() for line in letter.body.splitlines() if "password/reset/" in line)
    confirmation = client.get(link)
    assert confirmation.status_code in (200, 302)

    response = client.post(confirmation["Location"] if confirmation.status_code == 302 else link, {
        "new_password1": STRONG_PASSWORD,
        "new_password2": STRONG_PASSWORD,
    })
    assert response.status_code == 302
    owner_user.refresh_from_db()
    assert owner_user.check_password(STRONG_PASSWORD)


def test_password_reset_ignores_unknown_email(client):
    response = client.post(reverse("accounts:password_reset"), {"email": "unknown@example.org"})
    assert response.status_code == 302
    assert len(mail.outbox) == 0
