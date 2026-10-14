"""Однократный перенос исходных JSON в SQLite одной транзакцией."""

import argparse
import json
import sqlite3
from pathlib import Path

from db.database import BASE_DIR, DB_PATH, create_schema, get_connection


def read_records(path: Path) -> list[dict]:
    """Ошибка чтения/формата прерывает импорт, без пустых подстановок."""
    with path.open(encoding="utf-8") as source:
        records = json.load(source)
    if not isinstance(records, list) or any(
        not isinstance(record, dict) for record in records
    ):
        raise ValueError(f"Ожидается список записей: {path}")
    return records


def import_data(
    source_dir: str | Path = BASE_DIR / "data",
    database_path: str | Path = DB_PATH,
) -> dict[str, int]:
    """Импортировать в пустые таблицы; при ошибке отменить все вставки.

    Повторный импорт в заполненную базу запрещён: существующие данные
    не перезаписываются. Для нового снимка укажите другой database_path.
    """
    source_dir = Path(source_dir)
    movies = read_records(source_dir / "movies.json")
    users = read_records(source_dir / "users.json")
    ratings = read_records(source_dir / "ratings.json")
    create_schema(database_path)
    conn = get_connection(database_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        occupied = conn.execute(
            "SELECT (SELECT COUNT(*) FROM movies)"
            " + (SELECT COUNT(*) FROM users)"
            " + (SELECT COUNT(*) FROM ratings)"
        ).fetchone()[0]
        if occupied:
            raise ValueError(
                "База уже содержит данные. Для нового импорта задайте "
                "другой файл через --database."
            )
        conn.executemany(
            "INSERT INTO movies (id, title, genre, year, rating, duration, "
            "title_search, genre_search) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [(m["id"], m["title"], m["genre"], m["year"], m["rating"],
              m["duration"], m["title"].casefold(), m["genre"].casefold())
             for m in movies],
        )
        conn.executemany(
            "INSERT INTO users (id, name, favorite_genre, min_rating, "
            "favorite_genre_search) VALUES (?, ?, ?, ?, ?)",
            [(u["id"], u["name"], u["favorite_genre"], u["min_rating"],
              u["favorite_genre"].casefold()) for u in users],
        )
        conn.executemany(
            "INSERT INTO ratings (id, movie_id, user_id, score, "
            "is_cancelled) VALUES (?, ?, ?, ?, ?)",
            [(r["id"], r["movie_id"], r["user_id"], r["score"],
              int(r["is_cancelled"])) for r in ratings],
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return {"movies": len(movies), "users": len(users),
            "ratings": len(ratings)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=BASE_DIR / "data")
    parser.add_argument("--database", type=Path, default=DB_PATH)
    args = parser.parse_args()
    try:
        counts = import_data(args.source, args.database)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Импорт не выполнен: {error}\n")
    print("Импорт завершён:", counts)


if __name__ == "__main__":
    main()
