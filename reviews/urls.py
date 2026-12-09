from django.urls import path

from . import views

app_name = "reviews"
urlpatterns = [
    path("", views.RatingListView.as_view(), name="list"),
    path("add/", views.RatingCreateView.as_view(), name="create"),
    path(
        "<int:rating_id>/edit/", views.RatingUpdateView.as_view(), name="edit"
    ),
    path(
        "<int:rating_id>/cancel/",
        views.RatingCancelView.as_view(),
        name="cancel",
    ),
    path("<int:rating_id>/", views.RatingDetailView.as_view(), name="detail"),
]
