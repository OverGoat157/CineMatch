"""Проверка маршрутов, SQL-данных и HTTP-ответов веб-интерфейса."""

import json

import pytest
from django.contrib.staticfiles import finders
from django.test import override_settings
from django.urls import reverse

from db.database import get_connection
from db.import_json import import_data


@pytest.mark.parametrize("url, template", [
    ("/", "homepage/index.html"),
    ("/movies/", "catalog/movie_list.html"),
    ("/movies/1/", "catalog/movie_detail.html"),
    ("/ratings/", "reviews/rating_list.html"),
    ("/ratings/1/", "reviews/rating_detail.html"),
    ("/movies/recommendations/", "catalog/recommendations.html"),
    ("/statistics/", "homepage/statistics.html"),
])
def test_pages_are_available(client, url, template):
    response = client.get(url)
    assert response.status_code == 200
    assert response["Content-Type"] == "text/html; charset=utf-8"
    assert 'lang="ru"' in response.content.decode()
    assert template in [item.name for item in response.templates]
    assert "base.html" in [item.name for item in response.templates]
    assert "includes/navigation.html" in [t.name for t in response.templates]


@pytest.mark.parametrize("debug", [True, False])
@pytest.mark.parametrize("url", [
    "/missing/", "/movies/999999/", "/movies/text/",
    "/ratings/999999/", "/ratings/text/",
    "/movies/999999999999999999999999999/",
    "/ratings/999999999999999999999999999/",
])
def test_missing_routes_and_objects_return_404(client, url, debug):
    with override_settings(DEBUG=debug):
        assert client.get(url).status_code == 404


def test_named_routes():
    assert reverse("homepage:index") == "/"
    assert reverse("catalog:list") == "/movies/"
    assert reverse("catalog:detail", args=[7]) == "/movies/7/"
    assert reverse("reviews:list") == "/ratings/"
    assert reverse("reviews:detail", args=[9]) == "/ratings/9/"


def test_ratings_restore_linked_objects_and_escape_html(client, tmp_path):
    records = {
        "movies": [{"id": 7, "title": "<script>alert(1)</script>",
                    "genre": "Драма", "year": 2000,
                    "rating": 8.0, "duration": 100}],
        "users": [{"id": 3, "name": "Тестовый пользователь",
                   "favorite_genre": "Драма", "min_rating": 7.0}],
        "ratings": [{"id": 4, "movie_id": 7, "user_id": 3,
                     "score": 9, "is_cancelled": True}],
    }
    for name, data in records.items():
        (tmp_path / f"{name}.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8",
        )
    database_path = tmp_path / "custom.sqlite"
    import_data(tmp_path, database_path)
    with override_settings(SQL_DATABASE_PATH=database_path):
        response = client.get("/ratings/4/")
        html = response.content.decode()
        assert response.status_code == 200
        assert "Тестовый пользователь" in html
        assert "Отменена" in html
        assert 'href="/movies/7/"' in html
        assert "&lt;script&gt;" in html
        assert "<script>alert(1)</script>" not in html
        assert client.get("/movies/1/").status_code == 404


def test_empty_collections_still_return_pages(client, tmp_path):
    for name in ("movies", "users", "ratings"):
        (tmp_path / f"{name}.json").write_text("[]", encoding="utf-8")
    database_path = tmp_path / "empty.sqlite"
    import_data(tmp_path, database_path)
    with override_settings(SQL_DATABASE_PATH=database_path):
        movies = client.get("/movies/")
        ratings = client.get("/ratings/")
        assert movies.status_code == ratings.status_code == 200
        assert "Фильмы не найдены" in movies.content.decode()
        assert "Оценок пока нет" in ratings.content.decode()
        assert client.get("/").status_code == 200
        assert client.get("/statistics/").context["movie_count"] == 0
        assert "Зрителей пока нет" in client.get(
            "/movies/recommendations/",
        ).content.decode()


def test_search_and_genre_filter_work_together(client):
    response = client.get("/movies/", {"q": "  МАТРИЦА  ",
                                       "genre": "Фантастика"})
    assert [movie["id"] for movie in response.context["movies"]] == [5]
    assert response.context["query"] == "МАТРИЦА"
    assert 'href="/movies/5/"' in response.content.decode()
    response = client.get("/movies/", {"q": "Матрица", "genre": "Драма"})
    assert response.context["movies"] == []
    assert "Фильмы не найдены" in response.content.decode()


def test_catalog_is_sorted_by_rating(client):
    response = client.get("/movies/")
    scores = [movie["rating"] for movie in response.context["movies"]]
    assert scores == sorted(scores, reverse=True)


def test_custom_404_uses_shared_template(client):
    with override_settings(DEBUG=False):
        response = client.get("/movies/999999/")
    assert response.status_code == 404
    assert "404.html" in [item.name for item in response.templates]
    assert 'href="/movies/"' in response.content.decode()


def test_static_assets_are_found_and_linked(client):
    html = client.get("/").content.decode()
    for path in ("homepage/css/style.css", "homepage/js/main.js",
                 "homepage/img/logo.svg"):
        assert finders.find(path) is not None
        assert f"/static/{path}" in html


def test_pages_read_sqlite_instead_of_json(client, sql_database, tmp_path):
    conn = get_connection(sql_database)
    try:
        conn.execute(
            "UPDATE movies SET title = ?, title_search = ? WHERE id = 1",
            ("Из SQLite", "из sqlite"),
        )
        conn.commit()
    finally:
        conn.close()
    # Даже при отсутствующих JSON веб-страницы используют базу данных.
    with override_settings(DATA_DIR=tmp_path / "missing"):
        html = client.get("/movies/1/").content.decode()
        assert "Из SQLite" in html
        assert "Интерстеллар" not in html
        assert "Из SQLite" in client.get("/ratings/1/").content.decode()


def test_sql_recommendations(client):
    response = client.get("/movies/recommendations/", {"user_id": 1})
    assert [m["id"] for m in response.context["movies"]] == [2, 5]
    assert response.context["selected_user"]["name"] == "Алексей"


def test_statistics_include_zero_rating_groups_and_having(client):
    response = client.get("/statistics/")
    assert response.context["movie_count"] == 6
    assert response.context["active_count"] == 1
    assert len(response.context["movie_stats"]) == 6
    assert response.context["movie_stats"][1]["rating_count"] == 0
    assert "—" in response.content.decode()
    filtered = client.get("/statistics/", {"min_count": 1})
    assert [m["id"] for m in filtered.context["movie_stats"]] == [1]


def test_rating_status_filter(client):
    active = client.get("/ratings/", {"status": "active"})
    assert len(active.context["ratings"]) == 1
    cancelled = client.get("/ratings/", {"status": "cancelled"})
    assert cancelled.context["ratings"] == []


@pytest.mark.parametrize("url", [
    "/movies/recommendations/?user_id=abc",
    "/statistics/?min_count=-1", "/statistics/?min_count=abc",
    "/ratings/?status=unknown",
    "/movies/recommendations/?user_id=999999999999999999999999999",
])
def test_invalid_filter_values_return_400(client, url):
    assert client.get(url).status_code == 400


def test_missing_recommendation_user_returns_404(client):
    response = client.get("/movies/recommendations/?user_id=999999")
    assert response.status_code == 404
