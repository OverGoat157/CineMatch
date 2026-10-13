"""Связь веб-представлений с JSON-хранилищем и объектами ПР3."""

from django.conf import settings

from models import Movie, Rating
from storage import load_movies, load_ratings, load_users


def get_movies() -> list[Movie]:
    """Загрузить актуальный каталог независимо от рабочего каталога."""
    return load_movies(str(settings.DATA_DIR / "movies.json"))


def get_ratings() -> list[Rating]:
    """Восстановить оценки вместе со связанными фильмами и пользователями."""
    movies = get_movies()
    users = load_users(str(settings.DATA_DIR / "users.json"))
    return load_ratings(str(settings.DATA_DIR / "ratings.json"), movies, users)
