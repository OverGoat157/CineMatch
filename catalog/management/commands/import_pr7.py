"""Однократный перенос снимка ПР7 с сохранением ID и связей."""

import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import Movie, Viewer
from reviews.models import Rating


class Command(BaseCommand):
    help = "Перенос SQLite ПР7 в пустые ORM-таблицы (источник только читается)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--source", type=Path,
            default=settings.BASE_DIR / "data" / "cinematch.sqlite",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if Movie.objects.exists() or Viewer.objects.exists() \
                or Rating.objects.exists():
            raise CommandError(
                "ORM-таблицы не пусты: повторный импорт запрещён")
        source = options["source"].resolve()
        try:
            conn = sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            try:
                for row in conn.execute("SELECT * FROM movies"):
                    movie = Movie(**{key: row[key] for key in (
                        "id", "title", "genre", "year", "rating", "duration",
                    )})
                    movie.full_clean()
                    movie.save()
                for row in conn.execute("SELECT * FROM users"):
                    viewer = Viewer(**{key: row[key] for key in (
                        "id", "name", "favorite_genre", "min_rating",
                    )})
                    viewer.full_clean()
                    viewer.save()
                for row in conn.execute("SELECT * FROM ratings"):
                    rating = Rating(**{key: row[key] for key in (
                        "id", "movie_id", "user_id", "score",
                    )})
                    rating.status = (
                        Rating.Status.CANCELLED if row["is_cancelled"]
                        else Rating.Status.ACTIVE
                    )
                    rating.full_clean()
                    rating.save()
            finally:
                conn.close()
        except Exception as exc:
            raise CommandError(f"Перенос отменён: {exc}") from exc
        self.stdout.write(self.style.SUCCESS(
            f"Перенесено: {Movie.objects.count()} фильмов, "
            f"{Viewer.objects.count()} зрителей, "
            f"{Rating.objects.count()} оценок",
        ))
