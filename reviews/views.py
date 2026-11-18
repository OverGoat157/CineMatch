"""Оценки с поиском, фильтрацией, сортировкой и пагинацией."""
from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render

from cinematch.orm import rating_search
from cinematch.pagination import paginate
from reviews.models import Rating

RATING_SORTS = {
    "newest": ("-id",), "score": ("-score", "-id"),
    "movie": ("movie__title", "-id"), "viewer": ("user__name", "-id"),
}


def rating_list(request: HttpRequest) -> HttpResponse:
    status = request.GET.get("status", "all")
    sort = request.GET.get("sort", "newest")
    query = request.GET.get("q", "").strip()
    if status not in {"all", *Rating.Status.values} \
            or sort not in RATING_SORTS:
        return HttpResponseBadRequest("Некорректный фильтр или сортировка")
    ratings = rating_search(query, status).order_by(*RATING_SORTS[sort])
    context = paginate(request, ratings)
    context.update({
        "ratings": context["page_obj"].object_list,
        "selected_status": status, "selected_sort": sort, "query": query,
    })
    return render(request, "reviews/rating_list.html", context)


def rating_detail(request: HttpRequest, rating_id: int) -> HttpResponse:
    rating = get_object_or_404(
        Rating.objects.select_related("movie", "user"), pk=rating_id,
    )
    return render(request, "reviews/rating_detail.html", {"rating": rating})
