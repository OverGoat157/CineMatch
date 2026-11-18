from django.urls import path

from . import views

app_name = "reviews"
urlpatterns = [
    path("", views.rating_list, name="list"),
    path("add/", views.rating_create, name="create"),
    path("<int:rating_id>/edit/", views.rating_edit, name="edit"),
    path("<int:rating_id>/cancel/", views.rating_cancel, name="cancel"),
    path("<int:rating_id>/", views.rating_detail, name="detail"),
]
