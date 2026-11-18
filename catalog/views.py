"""Каталог и рекомендации на Django ORM."""
from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from .forms import MovieForm

from catalog.models import Movie, Viewer
from cinematch.orm import movie_search, recommendations_for
from cinematch.pagination import paginate

MOVIE_SORTS = {
    "rating": ("-rating", "id"), "title": ("title", "id"),
    "year": ("-year", "title", "id"),
}


def movie_list(request: HttpRequest) -> HttpResponse:
    query = request.GET.get("q", "").strip()
    genre = request.GET.get("genre", "").strip()
    sort = request.GET.get("sort", "rating")
    if sort not in MOVIE_SORTS:
        return HttpResponseBadRequest("Неизвестная сортировка")
    movies = movie_search(query, genre).order_by(*MOVIE_SORTS[sort])
    context = paginate(request, movies)
    context.update({
        "movies": context["page_obj"].object_list,
        "genres": Movie.objects.order_by("genre").values_list(
            "genre", flat=True,
        ).distinct(),
        "query": query, "selected_genre": genre, "selected_sort": sort,
    })
    return render(request, "catalog/movie_list.html", context)


def movie_detail(request: HttpRequest, movie_id: int) -> HttpResponse:
    movie = get_object_or_404(Movie, pk=movie_id)
    return render(request, "catalog/movie_detail.html", {"movie": movie})


def recommendations(request: HttpRequest) -> HttpResponse:
    user_id = request.GET.get("user_id", "").strip()
    selected_user = None
    movies = Movie.objects.none()
    if user_id:
        try:
            selected_id = int(user_id)
        except ValueError:
            return HttpResponseBadRequest("ID зрителя должен быть числом")
        if not 1 <= selected_id <= 2**63 - 1:
            return HttpResponseBadRequest("Недопустимый ID зрителя")
        selected_user = get_object_or_404(Viewer, pk=selected_id)
        movies = recommendations_for(selected_user)
    return render(request, "catalog/recommendations.html", {
        "users": Viewer.objects.all(), "selected_user": selected_user,
        "movies": movies,
    })


def movie_detail_slug(request: HttpRequest, slug: str) -> HttpResponse:
    movie = get_object_or_404(Movie, slug=slug)
    return render(request, "catalog/movie_detail.html", {"movie": movie})


def movie_create(request: HttpRequest) -> HttpResponse:
    form = MovieForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
    )
    if request.method == "POST" and form.is_valid():
        movie = form.save()
        messages.success(request, "Фильм добавлен.")
        return redirect(movie)
    return render(request, "catalog/movie_form.html", {
        "form": form, "title": "Добавить фильм",
    })


def movie_edit(request: HttpRequest, movie_id: int) -> HttpResponse:
    movie = get_object_or_404(Movie, pk=movie_id)
    form = MovieForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None, instance=movie,
    )
    if request.method == "POST" and form.is_valid():
        movie = form.save()
        messages.success(request, "Фильм изменён.")
        return redirect(movie)
    return render(request, "catalog/movie_form.html", {
        "form": form, "title": "Изменить фильм", "movie": movie,
    })
