"""Tests of the custom user model and the owner profile link (PR15)."""
import pytest
from django.contrib.auth import get_user_model

from registry.models import Owner
from registry.services import get_or_create_owner, sync_owner_profile

User = get_user_model()

pytestmark = pytest.mark.django_db


def test_user_string_returns_display_name():
    user = User(username="ivan", display_name="Иван Петров")
    assert str(user) == "Иван Петров"


def test_user_string_falls_back_to_username():
    user = User(username="ivan")
    assert str(user) == "ivan"


def test_password_is_hashed(password):
    user = User.objects.create_user(username="hashed", password=password)
    assert user.password != password
    assert password not in user.password
    assert user.check_password(password) is True
    assert user.check_password("wrong-password") is False


def test_new_user_has_no_owner_profile():
    user = User.objects.create_user(username="plain", password="StrongPass-2026")
    assert user.get_owner() is None


def test_get_or_create_owner_creates_profile_once(owner_user):
    owner = get_or_create_owner(owner_user)
    assert Owner.objects.filter(user=owner_user).count() == 1
    assert owner.full_name == owner_user.display_name
    assert get_or_create_owner(owner_user) == owner


def test_get_or_create_owner_fills_missing_values(password):
    user = User.objects.create_user(
        username="no-phone", password=password, display_name="Без Телефона"
    )
    owner = get_or_create_owner(user)
    assert owner.full_name == "Без Телефона"
    assert owner.phone == "—"


def test_sync_owner_profile_updates_contacts(owner_user):
    owner_user.display_name = "Новое Имя"
    owner_user.email = "new@example.org"
    owner_user.phone = "+7 900 555-44-33"
    owner_user.save()

    owner = sync_owner_profile(owner_user)
    owner.refresh_from_db()
    assert owner.full_name == "Новое Имя"
    assert owner.email == "new@example.org"
    assert owner.phone == "+7 900 555-44-33"


def test_sync_owner_profile_returns_none_without_profile(second_user):
    assert sync_owner_profile(second_user) is None


def test_staff_user_has_no_owner_profile(staff_user):
    assert staff_user.get_owner() is None
    assert staff_user.is_staff is True
