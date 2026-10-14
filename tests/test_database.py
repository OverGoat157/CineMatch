"""Целостность SQLite, транзакции импорта и смысл SQL-запросов."""

import json
import sqlite3
from contextlib import closing

import pytest

from db.database import BASE_DIR, create_schema, get_connection
from db.import_json import import_data
from db.queries import fetch_all, fetch_one, load_queries


def write_source(directory, records):
    for name, rows in records.items():
        (directory / f"{name}.json").write_text(
            json.dumps(rows, ensure_ascii=False), encoding="utf-8",
        )


def source_records():
    return {
        name: json.loads((BASE_DIR / "data" / f"{name}.json").read_text())
        for name in ("movies", "users", "ratings")
    }


def test_import_preserves_records_and_connections(sql_database):
    with closing(get_connection(sql_database)) as conn:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        keys = conn.execute("PRAGMA foreign_key_list(ratings)").fetchall()
        assert len(keys) == 2
        row = fetch_one("rating_detail", (1,), sql_database)
        assert isinstance(row, sqlite3.Row)
        assert row["movie_title"] == "Интерстеллар"
        assert row["user_name"] == "Алексей"
    for name in ("movies", "users", "ratings"):
        with closing(get_connection(sql_database)) as conn:
            rows = conn.execute(f"SELECT * FROM {name} ORDER BY id").fetchall()
        original = source_records()[name]
        restored = [{key: row[key] for key in original[0]} for row in rows]
        assert restored == original


@pytest.mark.parametrize("statement, parameters", [
    ("INSERT INTO ratings VALUES (?, ?, ?, ?, ?)", (2, 999, 1, 8, 0)),
    ("INSERT INTO ratings VALUES (?, ?, ?, ?, ?)", (2, 1, 999, 8, 0)),
    ("INSERT INTO ratings VALUES (?, ?, ?, ?, ?)", (2, 1, 1, 8, 0)),
    ("INSERT INTO ratings VALUES (?, ?, ?, ?, ?)", (2, 2, 1, 11, 0)),
    ("INSERT INTO ratings VALUES (?, ?, ?, ?, ?)", (2, 2, 1, 8, 2)),
    ("UPDATE movies SET title = NULL WHERE id = ?", (1,)),
])
def test_sql_constraints_reject_invalid_data(
    sql_database, statement, parameters,
):
    with closing(get_connection(sql_database)) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(statement, parameters)
        conn.rollback()


def test_cancelled_rating_allows_new_active_rating_in_sql(sql_database):
    with closing(get_connection(sql_database)) as conn:
        conn.execute("UPDATE ratings SET is_cancelled = 1 WHERE id = 1")
        conn.execute("INSERT INTO ratings VALUES (2, 1, 1, 7, 0)")
        conn.commit()
    assert len(fetch_all("rating_list", (-1, -1), sql_database)) == 2
    assert len(fetch_all("rating_list", (0, 0), sql_database)) == 1


def test_failed_import_rolls_back_every_table(tmp_path):
    records = source_records()
    records["ratings"][0]["movie_id"] = 999
    write_source(tmp_path, records)
    database_path = tmp_path / "rollback.sqlite"
    with pytest.raises(sqlite3.IntegrityError):
        import_data(tmp_path, database_path)
    with closing(get_connection(database_path)) as conn:
        for name in ("movies", "users", "ratings"):
            count = conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            assert count == 0


def test_repeat_import_and_schema_do_not_overwrite_data(sql_database):
    with pytest.raises(ValueError, match="уже содержит"):
        import_data(BASE_DIR / "data", sql_database)
    create_schema(sql_database)
    assert fetch_one("movie_count", (), sql_database)["total"] == 6
    assert fetch_one("rating_count", (), sql_database)["total"] == 1


def test_invalid_json_does_not_create_database(tmp_path):
    (tmp_path / "movies.json").write_text("{", encoding="utf-8")
    database_path = tmp_path / "invalid.sqlite"
    with pytest.raises(json.JSONDecodeError):
        import_data(tmp_path, database_path)
    assert not database_path.exists()


def test_missing_read_only_database_is_not_created(tmp_path):
    database_path = tmp_path / "missing.sqlite"
    with pytest.raises(sqlite3.OperationalError):
        get_connection(database_path, read_only=True)
    assert not database_path.exists()


def test_recommendations_ignore_cancelled_and_other_users_ratings(
    sql_database,
):
    with closing(get_connection(sql_database)) as conn:
        conn.execute("UPDATE ratings SET is_cancelled = 1 WHERE id = 1")
        conn.execute("INSERT INTO ratings VALUES (2, 2, 2, 8, 0)")
        conn.commit()
    movies = fetch_all("recommendations", (1, 1), sql_database)
    assert [movie["id"] for movie in movies] == [2, 5, 1]
    # Чужая оценка не мешает Алексею; отменённая не исключает Интерстеллар.
    assert 2 in [movie["id"] for movie in movies]
    assert 1 in [movie["id"] for movie in movies]


def test_left_join_count_and_having_ignore_cancelled_ratings(sql_database):
    with closing(get_connection(sql_database)) as conn:
        conn.execute("INSERT INTO ratings VALUES (2, 1, 2, 1, 1)")
        conn.commit()
    rows = fetch_all("movie_rating_stats", (0,), sql_database)
    assert rows[0]["rating_count"] == 1
    assert rows[0]["avg_score"] == 9.0
    assert rows[1]["rating_count"] == 0
    assert rows[1]["avg_score"] is None
    assert len(fetch_all("movie_rating_stats", (1,), sql_database)) == 1
    assert fetch_all("movie_rating_stats", (2,), sql_database) == []
    users = fetch_all("user_rating_stats", (), sql_database)
    assert users[1]["rating_count"] == 0
    assert fetch_one("rating_count", (), sql_database)["total"] == 2
    assert fetch_one("active_rating_count", (), sql_database)["total"] == 1


@pytest.mark.parametrize("query", ["' OR 1=1 --", "%", "_"])
def test_search_parameters_are_literal_data(sql_database, query):
    assert fetch_all("movie_search", (query, "", ""), sql_database) == []


def test_every_documented_query_executes(sql_database):
    samples = {
        "movie_list": (-1,), "user_list": (),
        "movie_search": ("матрица", "фантастика", "фантастика"),
        "movie_detail": (1,), "rating_list": (-1, -1),
        "rating_detail": (1,), "recommendations": (1, 1),
        "user_detail": (1,), "movie_count": (), "rating_count": (),
        "genre_stats": (), "movie_rating_stats": (0,),
        "user_rating_stats": (), "active_rating_count": (), "genre_list": (),
    }
    assert set(load_queries()) == set(samples)
    for name, parameters in samples.items():
        assert fetch_all(name, parameters, sql_database)
