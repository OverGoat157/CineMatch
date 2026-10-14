"""Каталог и рекомендации: SQL-результаты передаются в шаблоны."""

from django.http import (
    Http404, HttpRequest, HttpResponse, HttpResponseBadRequest,
)
from django.shortcuts import render

from cinematch.data import fetch_all, fetch_one


def movie_list(request: HttpRequest) -> HttpResponse:
    query = request.GET.get("q", "").strip()
    genre = request.GET.get("genre", "").strip()
    if query or genre:
        movies = fetch_all(
            "movie_search",
            (query.casefold(), genre.casefold(), genre.casefold()),
        )
    else:
        movies = fetch_all("movie_list", (-1,))
    context = {
        "movies": movies,
        "genres": [row["genre"] for row in fetch_all("genre_list")],
        "query": query,
        "selected_genre": genre,
    }
    return render(request, "catalog/movie_list.html", context)


def movie_detail(request: HttpRequest, movie_id: int) -> HttpResponse:
    if movie_id > 2**63 - 1:
        raise Http404("Фильм не найден")
    movie = fetch_one("movie_detail", (movie_id,))
    if movie is None:
        raise Http404("Фильм не найден")
    return render(request, "catalog/movie_detail.html", {"movie": movie})


def recommendations(request: HttpRequest) -> HttpResponse:
    users = fetch_all("user_list")
    user_id = request.GET.get("user_id", "").strip()
    selected_user = None
    movies = []
    if user_id:
        try:
            selected_id = int(user_id)
        except ValueError:
            return HttpResponseBadRequest(
                "Идентификатор зрителя должен быть числом",
            )
        if not 1 <= selected_id <= 2**63 - 1:
            return HttpResponseBadRequest("Недопустимый идентификатор зрителя")
        selected_user = fetch_one("user_detail", (selected_id,))
        if selected_user is None:
            raise Http404("Зритель не найден")
        movies = fetch_all("recommendations", (selected_id, selected_id))
    return render(request, "catalog/recommendations.html", {
        "users": users, "selected_user": selected_user, "movies": movies,
    })
