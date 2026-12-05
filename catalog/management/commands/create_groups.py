from django.contrib.auth.models import Group
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand

MODERATOR_GROUP = "Модератор продуктов"
MODERATOR_PERMISSIONS = ("can_unpublish_product", "delete_product")


class Command(BaseCommand):
    """Создаёт группу роли «Модератор продуктов» и выдаёт ей права."""

    help = (
        "Создаёт группу «Модератор продуктов» с правами can_unpublish_product "
        "и delete_product. Повторный запуск безопасен."
    )

    def handle(self, *args, **options):
        group, created = Group.objects.get_or_create(name=MODERATOR_GROUP)

        permissions = Permission.objects.filter(
            content_type__app_label="catalog",
            codename__in=MODERATOR_PERMISSIONS,
        )
        found = {permission.codename for permission in permissions}
        missing = set(MODERATOR_PERMISSIONS) - found

        group.permissions.set(permissions)

        status = "создана" if created else "обновлена"
        self.stdout.write(self.style.SUCCESS(f"Группа «{MODERATOR_GROUP}» {status}."))
        for permission in permissions.order_by("codename"):
            self.stdout.write(f"  • {permission.codename} — {permission.name}")

        if missing:
            self.stdout.write(self.style.WARNING(f"Не найдены права: {', '.join(sorted(missing))}"))
