"""Главная страница и обработчик ошибки 404."""

from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.utils import timezone

from cinematch.data import fetch_all, get_count


def index(request: HttpRequest) -> HttpResponse:
    context = {
        "movies": fetch_all("movie_list", (3,)),
        "movie_count": get_count("movie_count"),
        "rating_count": get_count("rating_count"),
        "today": timezone.localdate(),
    }
    return render(request, "homepage/index.html", context)


def statistics(request: HttpRequest) -> HttpResponse:
    try:
        min_count = int(request.GET.get("min_count", "0"))
    except ValueError:
        return HttpResponseBadRequest(
            "Количество оценок должно быть целым числом",
        )
    if not 0 <= min_count <= 1_000_000:
        return HttpResponseBadRequest("Количество оценок: от 0 до 1000000")
    return render(request, "homepage/statistics.html", {
        "movie_count": get_count("movie_count"),
        "rating_count": get_count("rating_count"),
        "active_count": get_count("active_rating_count"),
        "genre_stats": fetch_all("genre_stats"),
        "movie_stats": fetch_all("movie_rating_stats", (min_count,)),
        "user_stats": fetch_all("user_rating_stats"),
        "min_count": min_count,
    })


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    return render(request, "404.html", status=404)
