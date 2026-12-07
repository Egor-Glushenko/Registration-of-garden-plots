"""Custom user model of the project (PR14).

``display_name`` is shown in the interface instead of the technical login, and
``phone`` is copied into the owner profile of the registry.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models

from registry.validators import validate_phone


class User(AbstractUser):
    """Project user based on ``AbstractUser``."""

    display_name = models.CharField("Имя для отображения", max_length=150, blank=True)
    phone = models.CharField(
        "Телефон", max_length=40, blank=True, validators=[validate_phone]
    )

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return self.display_name or self.get_full_name() or self.username

    @property
    def title(self):
        """Name for the navigation bar."""
        return self.display_name or self.username

    def get_owner(self):
        """Owner profile of the registry or ``None`` for staff accounts."""
        return getattr(self, "owner_profile", None)
