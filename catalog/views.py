"""Просмотр, поиск и фильтрация каталога без изменения JSON."""

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

from cinematch.data import get_movies
from models.movies import (
    filter_movies_by_genre,
    find_movie_by_id,
    find_movies,
    sort_movies,
)


def movie_list(request: HttpRequest) -> HttpResponse:
    movies = get_movies()
    genres = sorted({movie.genre for movie in movies})
    query = request.GET.get("q", "").strip()
    genre = request.GET.get("genre", "").strip()
    if query:
        movies = find_movies(movies, query)
    if genre:
        movies = list(filter_movies_by_genre(movies, genre))
    context = {
        "movies": sort_movies(movies),
        "genres": genres,
        "query": query,
        "selected_genre": genre,
    }
    return render(request, "catalog/movie_list.html", context)


def movie_detail(request: HttpRequest, movie_id: int) -> HttpResponse:
    movie = find_movie_by_id(get_movies(), movie_id)
    if movie is None:
        raise Http404("Фильм не найден")
    return render(request, "catalog/movie_detail.html", {"movie": movie})
