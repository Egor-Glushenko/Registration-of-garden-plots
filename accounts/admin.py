"""Admin panel of the custom user model (PR14)."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """User list with the profile fields of the registry."""

    list_display = ("username", "display_name", "email", "phone", "is_staff", "is_active")
    list_filter = ("is_staff", "is_superuser", "is_active", "groups")
    search_fields = ("username", "display_name", "email", "phone")
    ordering = ("username",)
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Профиль реестра", {"fields": ("display_name", "phone")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Профиль реестра", {"fields": ("display_name", "email", "phone")}),
    )
