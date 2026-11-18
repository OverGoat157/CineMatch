"""Реальная миграция заполненной старой схемы в отдельном процессе/БД."""
import os
import subprocess
import sys


def test_pr9_to_pr10_preserves_cancelled_rows_and_fills_slugs(tmp_path):
    script = '''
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
'''
    result = subprocess.run(
        [sys.executable, '-c', script], capture_output=True, text=True,
        env={**os.environ, 'DJANGO_SETTINGS_MODULE': 'cinematch.settings',
             'DJANGO_DATABASE_PATH': str(tmp_path / 'migration.sqlite')},
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
