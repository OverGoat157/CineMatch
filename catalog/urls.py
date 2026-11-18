from django.urls import path

from . import views

app_name = "catalog"
urlpatterns = [
    path("", views.movie_list, name="list"),
    path("add/", views.movie_create, name="create"),
    path("<int:movie_id>/edit/", views.movie_edit, name="edit"),
    path("recommendations/", views.recommendations, name="recommendations"),
    path("film/<str:slug>/", views.movie_detail_slug, name="detail_slug"),
    path("<int:movie_id>/", views.movie_detail, name="detail"),
]
