"""Forms of the user subsystem (PR14)."""
from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)

from .models import User

INPUT = "form-control"


class StyledFormMixin:
    """Add the CSS class expected by the site styles."""

    def _style(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, (forms.CheckboxInput, forms.FileInput)):
                continue
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"{existing} {INPUT}".strip()


class RegisterForm(StyledFormMixin, UserCreationForm):
    """Registration: login, display name, e-mail and phone."""

    email = forms.EmailField(label="Электронная почта", required=True)
    display_name = forms.CharField(
        label="Имя для отображения",
        max_length=150,
        help_text="Так вас будет видно в интерфейсе реестра.",
    )
    phone = forms.CharField(
        label="Телефон",
        max_length=40,
        help_text="Например: +7 916 240-11-08.",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "display_name", "email", "phone")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Логин"
        self.fields["username"].help_text = "Латинские буквы и цифры, без пробелов."
        self._style()

    def clean_email(self):
        """E-mail is needed for the password reset, so it must be unique."""
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с такой почтой уже зарегистрирован.")
        return email


class LoginForm(StyledFormMixin, AuthenticationForm):
    """Login form with the site styling."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Логин"
        self.fields["password"].label = "Пароль"
        self._style()


class ProfileForm(StyledFormMixin, forms.ModelForm):
    """Profile: the login is read only, the rest is editable."""

    username = forms.CharField(label="Логин", disabled=True)

    class Meta:
        model = User
        fields = ("username", "display_name", "email", "phone")
        labels = {
            "display_name": "Имя для отображения",
            "email": "Электронная почта",
            "phone": "Телефон",
        }
        help_texts = {
            "display_name": "Показывается в навигации и в карточках реестра.",
            "email": "Используется для восстановления пароля.",
            "phone": "Контактный телефон владельца.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        duplicates = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("Эта почта уже занята другим пользователем.")
        return email


class StyledPasswordChangeForm(StyledFormMixin, PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class StyledSetPasswordForm(StyledFormMixin, SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class StyledPasswordResetForm(StyledFormMixin, PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()
