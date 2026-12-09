"""Совместимость встроенного Auth с сохранёнными профилями зрителей."""

from catalog.models import Viewer


def ensure_viewer(account):
    viewer, _ = Viewer.objects.get_or_create(
        account=account,
        defaults={
            "name": account.get_full_name()[:100] or account.username[:100],
            "favorite_genre": "",
            "min_rating": 0,
        },
    )
    return viewer
