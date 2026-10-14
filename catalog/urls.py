from django.urls import path

from . import views

app_name = "catalog"
urlpatterns = [
    path("", views.movie_list, name="list"),
    path("recommendations/", views.recommendations, name="recommendations"),
    path("<int:movie_id>/", views.movie_detail, name="detail"),
]
