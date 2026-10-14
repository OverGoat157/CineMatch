"""Оценки и связанные данные, полученные SQL JOIN."""

from django.http import (
    Http404, HttpRequest, HttpResponse, HttpResponseBadRequest,
)
from django.shortcuts import render

from cinematch.data import fetch_all, fetch_one


def rating_list(request: HttpRequest) -> HttpResponse:
    status = request.GET.get("status", "all")
    statuses = {"all": -1, "active": 0, "cancelled": 1}
    if status not in statuses:
        return HttpResponseBadRequest("Неизвестный статус оценки")
    value = statuses[status]
    return render(request, "reviews/rating_list.html", {
        "ratings": fetch_all("rating_list", (value, value)),
        "selected_status": status,
    })


def rating_detail(request: HttpRequest, rating_id: int) -> HttpResponse:
    if rating_id > 2**63 - 1:
        raise Http404("Оценка не найдена")
    rating = fetch_one("rating_detail", (rating_id,))
    if rating is None:
        raise Http404("Оценка не найдена")
    return render(request, "reviews/rating_detail.html", {"rating": rating})
