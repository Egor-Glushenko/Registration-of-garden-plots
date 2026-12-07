"""Tests of the forms of the user subsystem (PR15)."""
import pytest

from accounts.forms import LoginForm, ProfileForm, RegisterForm

pytestmark = pytest.mark.django_db


def test_register_form_rejects_duplicate_email(owner_user):
    form = RegisterForm(data={
        "username": "another",
        "display_name": "Другой Пользователь",
        "email": owner_user.email.upper(),
        "phone": "+7 900 123-45-67",
        "password1": "Str0ng-Pass-2026",
        "password2": "Str0ng-Pass-2026",
    })
    assert form.is_valid() is False
    assert "уже зарегистрирован" in form.errors["email"][0]


def test_register_form_normalises_email():
    form = RegisterForm(data={
        "username": "normalised",
        "display_name": "Нормализация",
        "email": "  Mixed@Example.ORG ",
        "phone": "+7 900 123-45-67",
        "password1": "Str0ng-Pass-2026",
        "password2": "Str0ng-Pass-2026",
    })
    assert form.is_valid(), form.errors
    assert form.cleaned_data["email"] == "mixed@example.org"


def test_register_form_requires_matching_passwords():
    form = RegisterForm(data={
        "username": "mismatch",
        "display_name": "Пароли",
        "email": "mismatch@example.org",
        "phone": "+7 900 123-45-67",
        "password1": "Str0ng-Pass-2026",
        "password2": "Another-Pass-2026",
    })
    assert form.is_valid() is False
    assert "password2" in form.errors


def test_profile_form_keeps_the_login_readonly(logged_client, owner_user):
    form = ProfileForm(instance=owner_user)
    assert form.fields["username"].disabled is True


def test_profile_form_rejects_foreign_email(owner_user, second_user):
    form = ProfileForm(
        data={
            "username": owner_user.username,
            "display_name": "Имя",
            "email": second_user.email,
            "phone": owner_user.phone,
        },
        instance=owner_user,
    )
    assert form.is_valid() is False
    assert "уже занята" in form.errors["email"][0]


def test_profile_form_accepts_own_email(owner_user):
    form = ProfileForm(
        data={
            "username": owner_user.username,
            "display_name": "Новое Имя",
            "email": owner_user.email,
            "phone": owner_user.phone,
        },
        instance=owner_user,
    )
    assert form.is_valid(), form.errors


def test_login_form_has_styled_widgets():
    form = LoginForm()
    assert form.fields["username"].label == "Логин"
    assert "form-control" in form.fields["password"].widget.attrs["class"]
