"""Подключение к SQLite с именованными строками и проверкой связей."""

import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "cinematch.sqlite"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"


def get_connection(
    database_path: str | Path = DB_PATH,
    *,
    read_only: bool = False,
) -> sqlite3.Connection:
    """Открыть соединение. Чтение не создаёт пустой файл при неверном пути."""
    path = Path(database_path).resolve()
    if read_only:
        conn = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    else:
        conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(database_path: str | Path = DB_PATH) -> None:
    """Создать файл и таблицы, не удаляя существующие записи."""
    conn = get_connection(database_path)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()
