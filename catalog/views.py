"""Просмотр каталога и отдельных фильмов."""

from django.http import Http404, HttpRequest, HttpResponse
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from cinematch.data import get_movies
from homepage.views import page
from models.movies import find_movie_by_id


def movie_list(request: HttpRequest) -> HttpResponse:
    movies = get_movies()
    content = format_html_join(
        "", '<li><a href="{}">{}</a> · {} · {}</li>',
        ((reverse("catalog:detail", args=[m.id]), m.title, m.year, m.genre)
         for m in movies),
    )
    return page("Каталог фильмов", format_html("<ul>{}</ul>", content))


def movie_detail(request: HttpRequest, movie_id: int) -> HttpResponse:
    movie = find_movie_by_id(get_movies(), movie_id)
    if movie is None:
        raise Http404("Фильм не найден")
    content = format_html(
        '<p>{} · {} · {} мин.</p><p>Рейтинг: {}/10</p>'
        '<a href="{}">Вернуться в каталог</a>',
        movie.genre, movie.year, movie.duration, movie.rating,
        reverse("catalog:list"),
    )
    return page(movie.title, content)
