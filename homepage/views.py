"""Главная страница и обработчик ошибки 404."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone

from cinematch.data import get_movies, get_ratings
from models.movies import sort_movies


def index(request: HttpRequest) -> HttpResponse:
    movies = get_movies()
    context = {
        "movies": sort_movies(movies)[:3],
        "movie_count": len(movies),
        "rating_count": len(get_ratings()),
        "today": timezone.localdate(),
    }
    return render(request, "homepage/index.html", context)


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    return render(request, "404.html", status=404)
