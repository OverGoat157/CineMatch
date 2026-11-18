"""Обычные функции представлений: список, создание, изменение и отмена."""
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from cinematch.orm import rating_search
from cinematch.pagination import paginate
from .forms import RATING_SORTS, RatingFilterForm, RatingForm
from .models import Rating


def rating_list(request: HttpRequest) -> HttpResponse:
    form = RatingFilterForm(request.GET)
    ratings = Rating.objects.none()
    valid = form.is_valid()
    if valid:
        data = form.cleaned_data
        ratings = rating_search(data["q"], data["status"] or "all")
        if data["movie"]:
            ratings = ratings.filter(movie=data["movie"])
        if data["user"]:
            ratings = ratings.filter(user=data["user"])
        if data["reviewed_on"]:
            ratings = ratings.for_date(data["reviewed_on"])
        ratings = ratings.order_by(*RATING_SORTS[data["sort"] or "newest"])
    context = paginate(request, ratings)
    context.update({"ratings": context["page_obj"].object_list, "form": form})
    return render(
        request, "reviews/rating_list.html", context,
        status=200 if valid else 400,
    )


def rating_detail(request: HttpRequest, rating_id: int) -> HttpResponse:
    rating = get_object_or_404(Rating.objects.with_related(), pk=rating_id)
    return render(request, "reviews/rating_detail.html", {"rating": rating})


def rating_create(request: HttpRequest) -> HttpResponse:
    form = RatingForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                rating = form.save()
        except IntegrityError:
            form.add_error(None, "Оценка уже появилась. Обновите страницу.")
        else:
            messages.success(request, "Оценка добавлена.")
            return redirect(rating)
    return render(request, "reviews/rating_form.html", {
        "form": form, "title": "Добавить оценку",
    })


def rating_edit(request: HttpRequest, rating_id: int) -> HttpResponse:
    rating = get_object_or_404(Rating.objects.active(), pk=rating_id)
    form = RatingForm(
        request.POST if request.method == "POST" else None, instance=rating,
    )
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                rating = form.save()
        except IntegrityError:
            form.add_error(None, "У зрителя уже есть активная оценка фильма.")
        else:
            messages.success(request, "Оценка изменена.")
            return redirect(rating)
    return render(request, "reviews/rating_form.html", {
        "form": form, "title": "Изменить оценку", "rating": rating,
    })


@require_POST
def rating_cancel(request: HttpRequest, rating_id: int) -> HttpResponse:
    rating = get_object_or_404(Rating, pk=rating_id)
    if rating.status == Rating.Status.ACTIVE:
        rating.cancel()
        messages.success(request, "Оценка отменена. История сохранена.")
    return redirect(rating)
