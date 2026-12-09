"""Реальная миграция заполненной старой схемы в отдельном процессе/БД."""

import os
import subprocess
import sys


def test_pr9_to_pr10_preserves_cancelled_rows_and_fills_slugs(tmp_path):
    script = """
import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
executor = MigrationExecutor(connection)
old = [("reviews", "0001_initial")]
executor.migrate(old)
apps = executor.loader.project_state(old).apps
Movie = apps.get_model("catalog", "Movie")
Viewer = apps.get_model("catalog", "Viewer")
Rating = apps.get_model("reviews", "Rating")
for pk in (1, 2):
    Movie.objects.create(id=pk, title="Тест", genre="Драма", year=2000,
                         rating=8, duration=160,
                         title_search="тест", genre_search="драма")
Viewer.objects.create(id=1, name="ЗРИТЕЛЬ",
                      favorite_genre="Драма", min_rating=7)
Rating.objects.create(movie_id=1, user_id=1, score=8, is_cancelled=False)
Rating.objects.create(movie_id=1, user_id=1, score=7, is_cancelled=True)
executor = MigrationExecutor(connection)
executor.migrate(executor.loader.graph.leaf_nodes())
from catalog.models import Movie, Viewer
from reviews.models import Rating
statuses = set(Rating.objects.values_list("status", flat=True))
assert statuses == {"active", "cancelled"}
assert Movie.objects.get(pk=1).slug != Movie.objects.get(pk=2).slug
assert Movie.objects.get(pk=1).is_long
assert Viewer.objects.get(pk=1).name_search == "зритель"
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        env={
            **os.environ,
            "DJANGO_SETTINGS_MODULE": "cinematch.settings",
            "DJANGO_DATABASE_PATH": str(tmp_path / "migration.sqlite"),
        },
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_legacy_auth_upgrade_preserves_users_groups_and_ratings(tmp_path):
    """Переход заполненной базы на AbstractUser без удаления таблиц."""
    database = str(tmp_path / "legacy-auth.sqlite")
    env = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "cinematch.settings",
        "DJANGO_DATABASE_PATH": database,
        "CINEMATCH_LEGACY_AUTH": "1",
    }
    seed = """
import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
executor = MigrationExecutor(connection)
executor.migrate([('auth', '0012_alter_user_first_name_max_length'),
                  ('admin', '0003_logentry_add_action_flag_choices'),
                  ('sessions', '0001_initial'),
                  ('catalog', '0003_movie_poster'),
                  ('reviews', '0003_alter_rating_score')])
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
account = get_user_model().objects.create_user(
    'legacy', password='LegacyPass!7924', is_staff=True)
group = Group.objects.create(name='Existing group')
from django.contrib.contenttypes.models import ContentType
content_type = ContentType.objects.create(app_label='catalog', model='movie')
permission = Permission.objects.create(
    codename='view_movie', name='View movie', content_type=content_type)
group.permissions.add(permission)
account.groups.add(group)
apps = executor.loader.project_state([
    ('catalog', '0003_movie_poster'),
    ('reviews', '0003_alter_rating_score')]).apps
Movie = apps.get_model('catalog', 'Movie')
Viewer = apps.get_model('catalog', 'Viewer')
Rating = apps.get_model('reviews', 'Rating')
for pk in range(1, 7):
    Movie.objects.create(id=pk, title=f'Фильм {pk}', genre='Драма',
                         year=2000, rating=8, duration=100, slug=f'film-{pk}')
for pk in (1, 2):
    Viewer.objects.create(id=pk, name=f'Зритель {pk}',
                          favorite_genre='Драма', min_rating=7)
Rating.objects.create(movie_id=1, user_id=1, score=8)
"""
    result = subprocess.run(
        [sys.executable, "-c", seed],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    result = subprocess.run(
        [
            sys.executable,
            "manage.py",
            "migrate",
            "accounts",
            "0001",
            "--noinput",
        ],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    env.pop("CINEMATCH_LEGACY_AUTH")
    upgrade = """
import django
django.setup()
from django.core.management import call_command
call_command('migrate', interactive=False, verbosity=0)
from django.contrib.auth import get_user_model
from catalog.models import Movie, Viewer
from reviews.models import Rating
User = get_user_model()
assert User._meta.label == 'accounts.User'
account = User.objects.get(username='legacy')
assert account.pk == 1 and account.check_password('LegacyPass!7924')
assert account.groups.get().name == 'Existing group'
assert account.has_perm('catalog.view_movie')
assert (Movie.objects.count(), Viewer.objects.count(),
        Rating.objects.count()) == (6, 2, 1)
assert Rating.objects.get(pk=1).user_id == 1
assert not Viewer.objects.exclude(account=None).exists()
"""
    result = subprocess.run(
        [sys.executable, "-c", upgrade],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
