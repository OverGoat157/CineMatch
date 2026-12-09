"""Главная, статистика, статичная страница и обработчики ошибок."""

from django.http import HttpResponseBadRequest
from django.shortcuts import render
from django.utils import timezone
from django.views.generic import TemplateView

from catalog.models import Movie
from cinematch.mixins import DataMixin
from cinematch.orm import statistics_data
from reviews.models import Rating


class IndexView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    title = "Кино на ваш вкус"

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            **kwargs,
            movies=Movie.objects.order_by("-rating", "id")[:3],
            movie_count=Movie.objects.count(),
            rating_count=Rating.objects.count(),
            today=timezone.localdate(),
        )


class AboutView(DataMixin, TemplateView):
    template_name = "homepage/about.html"
    title = "О проекте"


class StatisticsView(DataMixin, TemplateView):
    template_name = "homepage/statistics.html"
    title = "Статистика"

    def get(self, request, *args, **kwargs):
        try:
            self.min_count = int(request.GET.get("min_count", "0"))
        except ValueError:
            return HttpResponseBadRequest(
                "Количество должно быть целым числом"
            )
        if not 0 <= self.min_count <= 1_000_000:
            return HttpResponseBadRequest("Количество оценок: от 0 до 1000000")
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            **kwargs,
            **statistics_data(self.min_count),
            min_count=self.min_count,
        )


def page_not_found(request, exception):
    return render(request, "404.html", status=404)


def permission_denied(request, exception):
    return render(request, "403.html", status=403)


def server_error(request):
    return render(request, "500.html", status=500)


def csrf_failure(request, reason=""):
    return render(request, "403_csrf.html", status=403)
