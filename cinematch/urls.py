"""Общие маршруты сайта."""

from django.urls import include, path

handler404 = "homepage.views.page_not_found"

urlpatterns = [
    path("", include("homepage.urls")),
    path("movies/", include("catalog.urls")),
    path("ratings/", include("reviews.urls")),
]
