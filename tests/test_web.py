"""Проверка маршрутов, JSON-данных и HTTP-ответов веб-интерфейса."""

import json

import pytest
from django.test import override_settings
from django.urls import reverse


@pytest.mark.parametrize("url", [
    "/", "/movies/", "/movies/1/", "/ratings/", "/ratings/1/",
])
def test_pages_are_available(client, url):
    response = client.get(url)
    assert response.status_code == 200
    assert response["Content-Type"] == "text/html; charset=utf-8"
    assert 'lang="ru"' in response.content.decode()


@pytest.mark.parametrize("debug", [True, False])
@pytest.mark.parametrize("url", [
    "/missing/", "/movies/999999/", "/movies/text/",
    "/ratings/999999/", "/ratings/text/",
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
    with override_settings(DATA_DIR=tmp_path):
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
    with override_settings(DATA_DIR=tmp_path):
        assert client.get("/movies/").status_code == 200
        assert client.get("/ratings/").status_code == 200
