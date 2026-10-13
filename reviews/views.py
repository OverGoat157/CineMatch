"""Просмотр оценок с данными связанных фильмов и пользователей."""

from django.http import Http404, HttpRequest, HttpResponse
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from cinematch.data import get_ratings
from homepage.views import page


def rating_list(request: HttpRequest) -> HttpResponse:
    ratings = get_ratings()
    content = format_html_join(
        "", '<li><a href="{}">{} — {}</a>: {}/10 · {}</li>',
        ((reverse("reviews:detail", args=[r.id]), r.user.name, r.movie.title,
          r.score, "Отменена" if r.is_cancelled else "Активна")
         for r in ratings),
    )
    return page("Оценки фильмов", format_html("<ul>{}</ul>", content))


def rating_detail(request: HttpRequest, rating_id: int) -> HttpResponse:
    rating = next((r for r in get_ratings() if r.id == rating_id), None)
    if rating is None:
        raise Http404("Оценка не найдена")
    content = format_html(
        '<p>{}: <a href="{}">{}</a> — {}/10</p><p>{}</p>',
        rating.user.name,
        reverse("catalog:detail", args=[rating.movie.id]),
        rating.movie.title, rating.score,
        "Отменена" if rating.is_cancelled else "Активна",
    )
    return page(f"Оценка № {rating.id}", content)
