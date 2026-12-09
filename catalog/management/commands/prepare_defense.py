"""Воспроизводимые демонстрационные записи и локальные аккаунты для защиты."""
import json
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import Movie, Viewer
from reviews.models import Rating

User = get_user_model()


class Command(BaseCommand):
    help = 'Добавить помеченные демоданные и локальные аккаунты без перезаписи'

    @transaction.atomic
    def handle(self, *args, **options):
        if Movie.objects.count() < 2:
            raise CommandError('Сначала выполните import_pr7')
        group, _ = Group.objects.get_or_create(name='Наблюдатели CineMatch')
        group.permissions.set(Permission.objects.filter(
            content_type__app_label__in=['catalog', 'reviews'],
            codename__startswith='view_',
        ))
        access = {}
        for username in ['defense_admin', 'defense_observer']:
            if User.objects.filter(username=username).exists():
                continue
            password = secrets.token_urlsafe(18)
            account = User.objects.create_user(
                username, password=password, is_staff=True,
                is_superuser=(username == 'defense_admin'),
            )
            if username == 'defense_observer':
                account.groups.add(group)
            access[username] = password
        folder = settings.BASE_DIR / '.local'
        folder.mkdir(exist_ok=True)
        path = folder / 'defense-access.json'
        previous = json.loads(path.read_text()) if path.exists() else {}
        path.write_text(json.dumps({**previous, **access}, indent=2))
        path.chmod(0o600)
        for number in range(1, 9):
            viewer, _ = Viewer.objects.get_or_create(
                name=f'Демо зритель {number:02d}',
                defaults={'favorite_genre': 'Фантастика', 'min_rating': 8},
            )
            for movie in Movie.objects.order_by('id')[:2]:
                # Существующие демонстрационные оценки не меняем.
                if not Rating.objects.filter(
                    movie=movie, user=viewer,
                ).exists():
                    status = Rating.Status.ACTIVE
                    if number == 7:
                        status = Rating.Status.CANCELLED
                    elif number == 8:
                        status = Rating.Status.ARCHIVED
                    Rating.objects.create(
                        movie=movie, user=viewer, score=6 + number % 5,
                        status=status,
                    )
        self.stdout.write(self.style.SUCCESS(
            'Демоданные готовы. Доступы: .local/defense-access.json',
        ))
