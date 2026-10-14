"""Адаптер SQL-слоя к настройкам Django. JSON здесь больше не читается."""

import sqlite3

from django.conf import settings

from db import queries
from db.queries import Parameters


def fetch_all(name: str, parameters: Parameters = ()) -> list[sqlite3.Row]:
    return queries.fetch_all(name, parameters, settings.SQL_DATABASE_PATH)


def fetch_one(name: str, parameters: Parameters = ()) -> sqlite3.Row | None:
    return queries.fetch_one(name, parameters, settings.SQL_DATABASE_PATH)


def get_count(name: str) -> int:
    """COUNT всегда возвращает строку, даже для пустой таблицы."""
    row = fetch_one(name)
    assert row is not None
    return int(row["total"])
