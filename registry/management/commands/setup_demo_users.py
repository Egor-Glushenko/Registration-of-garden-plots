"""Create the demo accounts, the staff group and its permissions (PR14).

Two owner accounts are linked to the owners of the demo registry, the third one
is a staff account of the group «Реестр». The command is idempotent: it can be
run after every database reset.
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction

from registry.models import Owner

User = get_user_model()

GROUP_NAME = "Реестр"

DEMO_USERS = [
    ("maria", "maria@example.org", "Иванова Мария Петровна", "+7 916 240-11-08", False),
    ("petr", "petr@example.org", "Петров Сергей Николаевич", "+7 925 771-42-19", False),
    ("manager", "manager@example.org", "Менеджер реестра", "+7 900 000-00-00", True),
]

GROUP_PERMISSIONS = [
    "view_plot", "change_plot", "can_release_plot",
    "view_owner", "view_lease", "change_lease", "view_payment",
]


class Command(BaseCommand):
    help = "Создаёт демонстрационных пользователей и группу «Реестр» с разрешениями."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="Garden2026!",
            help="Пароль демонстрационных учётных записей.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        password = options["password"]

        group, _ = Group.objects.get_or_create(name=GROUP_NAME)
        permissions = Permission.objects.filter(
            content_type__app_label="registry", codename__in=GROUP_PERMISSIONS
        )
        group.permissions.set(permissions)

        created = []
        for username, email, display_name, phone, is_staff in DEMO_USERS:
            user, _ = User.objects.update_or_create(
                username=username,
                defaults={
                    "email": email,
                    "display_name": display_name,
                    "phone": phone,
                    "is_staff": is_staff,
                },
            )
            user.set_password(password)
            user.save(update_fields=["password"])
            if is_staff:
                user.groups.add(group)
            else:
                owner = Owner.objects.filter(full_name=display_name).first()
                if owner is not None:
                    owner.user = user
                    owner.save(update_fields=["user"])
            created.append(username)

        self.stdout.write(self.style.SUCCESS(
            f"Пользователи: {', '.join(created)} | группа «{GROUP_NAME}»: "
            f"{group.permissions.count()} разрешений | пароль: {password}"
        ))
