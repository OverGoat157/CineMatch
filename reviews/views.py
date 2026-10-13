"""Оценки с данными связанных фильмов и пользователей."""

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

from cinematch.data import get_ratings


def rating_list(request: HttpRequest) -> HttpResponse:
    return render(request, "reviews/rating_list.html", {
        "ratings": get_ratings(),
    })


def rating_detail(request: HttpRequest, rating_id: int) -> HttpResponse:
    rating = next((r for r in get_ratings() if r.id == rating_id), None)
    if rating is None:
        raise Http404("Оценка не найдена")
    return render(request, "reviews/rating_detail.html", {"rating": rating})
