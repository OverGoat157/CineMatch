from django.urls import path

from . import views

app_name = "reviews"
urlpatterns = [
    path("", views.rating_list, name="list"),
    path("<int:rating_id>/", views.rating_detail, name="detail"),
]
