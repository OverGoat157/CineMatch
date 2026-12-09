"""Каталог на CBV; запись разрешена редакторам каталога."""

from django.contrib import messages
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
)
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404
from django.views.generic import CreateView, DetailView, ListView, UpdateView
from django.views.generic import TemplateView

from catalog.models import Movie, Viewer
from cinematch.mixins import DataMixin
from cinematch.orm import movie_search, recommendations_for
from .forms import MovieForm

MOVIE_SORTS = {
    "rating": ("-rating", "id"),
    "title": ("title", "id"),
    "year": ("-year", "title", "id"),
}


class MovieListView(DataMixin, ListView):
    model = Movie
    context_object_name = "movies"
    title = "Каталог фильмов"
    ordering = ("-rating", "id")

    def get(self, request, *args, **kwargs):
        if request.GET.get("sort", "rating") not in MOVIE_SORTS:
            return HttpResponseBadRequest("Неизвестная сортировка")
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return movie_search(
            self.request.GET.get("q", "").strip(),
            self.request.GET.get("genre", "").strip(),
        ).order_by(*MOVIE_SORTS[self.request.GET.get("sort", "rating")])

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            **kwargs,
            genres=Movie.objects.order_by("genre")
            .values_list("genre", flat=True)
            .distinct(),
            query=self.request.GET.get("q", "").strip(),
            selected_genre=self.request.GET.get("genre", "").strip(),
            selected_sort=self.request.GET.get("sort", "rating"),
        )


class MovieDetailView(DataMixin, DetailView):
    model = Movie
    pk_url_kwarg = "movie_id"
    context_object_name = "movie"
    title = "О фильме"


class MovieSlugDetailView(MovieDetailView):
    slug_url_kwarg = "slug"


class MovieCreateView(
    LoginRequiredMixin, PermissionRequiredMixin, DataMixin, CreateView
):
    model = Movie
    form_class = MovieForm
    permission_required = "catalog.add_movie"
    title = "Добавить фильм"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Фильм добавлен.")
        return response


class MovieUpdateView(
    LoginRequiredMixin, PermissionRequiredMixin, DataMixin, UpdateView
):
    model = Movie
    form_class = MovieForm
    pk_url_kwarg = "movie_id"
    permission_required = "catalog.change_movie"
    title = "Изменить фильм"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Фильм изменён.")
        return response


class RecommendationsView(DataMixin, TemplateView):
    template_name = "catalog/recommendations.html"
    title = "Что посмотреть"

    def get(self, request, *args, **kwargs):
        user_id = request.GET.get("user_id", "").strip()
        self.selected_user = None
        self.movies = Movie.objects.none()
        if user_id:
            try:
                selected_id = int(user_id)
            except ValueError:
                return HttpResponseBadRequest("ID зрителя должен быть числом")
            if not 1 <= selected_id <= 2**63 - 1:
                return HttpResponseBadRequest("Недопустимый ID зрителя")
            self.selected_user = get_object_or_404(Viewer, pk=selected_id)
            self.movies = recommendations_for(self.selected_user)
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            **kwargs,
            users=Viewer.objects.all(),
            selected_user=self.selected_user,
            movies=self.movies,
        )
