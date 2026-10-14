"""Выполнение именованных запросов из общего SQL-файла."""

import re
import sqlite3
from functools import lru_cache
from pathlib import Path

from db.database import BASE_DIR, DB_PATH, get_connection

Parameters = tuple[str | int | float, ...]


@lru_cache(maxsize=1)
def load_queries() -> dict[str, str]:
    """Прочитать запросы один раз; каждый блок начинается с -- name:."""
    source = (BASE_DIR / "sql" / "queries.sql").read_text(encoding="utf-8")
    blocks = re.split(r"^-- name: (\w+)\s*$", source, flags=re.MULTILINE)
    return {blocks[i]: blocks[i + 1].strip()
            for i in range(1, len(blocks), 2)}


def fetch_all(
    name: str,
    parameters: Parameters = (),
    database_path: str | Path = DB_PATH,
) -> list[sqlite3.Row]:
    """Получить все строки; параметры связываются отдельно от SQL-текста."""
    conn = get_connection(database_path, read_only=True)
    try:
        return conn.execute(load_queries()[name], parameters).fetchall()
    finally:
        conn.close()


def fetch_one(
    name: str,
    parameters: Parameters = (),
    database_path: str | Path = DB_PATH,
) -> sqlite3.Row | None:
    """Получить одну строку либо None, если объект не найден."""
    conn = get_connection(database_path, read_only=True)
    try:
        return conn.execute(load_queries()[name], parameters).fetchone()
    finally:
        conn.close()
