"""Главная, ORM-статистика и обработчик 404."""
from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.utils import timezone

from catalog.models import Movie
from cinematch.orm import statistics_data
from reviews.models import Rating


def index(request: HttpRequest) -> HttpResponse:
    return render(request, "homepage/index.html", {
        "movies": Movie.objects.order_by("-rating", "id")[:3],
        "movie_count": Movie.objects.count(),
        "rating_count": Rating.objects.count(),
        "today": timezone.localdate(),
    })


def statistics(request: HttpRequest) -> HttpResponse:
    try:
        min_count = int(request.GET.get("min_count", "0"))
    except ValueError:
        return HttpResponseBadRequest("Количество должно быть целым числом")
    if not 0 <= min_count <= 1_000_000:
        return HttpResponseBadRequest("Количество оценок: от 0 до 1000000")
    return render(request, "homepage/statistics.html", {
        **statistics_data(min_count), "min_count": min_count,
    })


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    return render(request, "404.html", status=404)
