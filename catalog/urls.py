from django.urls import path

from . import views

app_name = "catalog"
urlpatterns = [
    path("", views.MovieListView.as_view(), name="list"),
    path("add/", views.MovieCreateView.as_view(), name="create"),
    path("<int:movie_id>/edit/", views.MovieUpdateView.as_view(), name="edit"),
    path(
        "recommendations/",
        views.RecommendationsView.as_view(),
        name="recommendations",
    ),
    path(
        "film/<str:slug>/",
        views.MovieSlugDetailView.as_view(),
        name="detail_slug",
    ),
    path("<int:movie_id>/", views.MovieDetailView.as_view(), name="detail"),
]
