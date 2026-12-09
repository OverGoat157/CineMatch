"""Идемпотентная настройка группы редакторов без выдачи прав посетителям."""

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = (
        "Создать группу редакторов; --username добавляет существующий аккаунт"
    )

    def add_arguments(self, parser):
        parser.add_argument("--username")
        parser.add_argument("--revoke", action="store_true")

    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name="Редакторы каталога")
        group.permissions.set(
            Permission.objects.filter(
                content_type__app_label="catalog",
                content_type__model="movie",
                codename__in=["view_movie", "add_movie", "change_movie"],
            )
        )
        if options["username"]:
            try:
                account = get_user_model().objects.get(
                    username=options["username"]
                )
            except get_user_model().DoesNotExist as exc:
                raise CommandError("Учётная запись не найдена") from exc
            if options["revoke"]:
                account.groups.remove(group)
            else:
                account.groups.add(group)
        self.stdout.write(self.style.SUCCESS("Группа редакторов настроена."))
