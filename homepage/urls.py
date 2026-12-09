from django.urls import path

from . import views

app_name = "homepage"
urlpatterns = [
    path("about/", views.AboutView.as_view(), name="about"),
    path("", views.IndexView.as_view(), name="index"),
    path("statistics/", views.StatisticsView.as_view(), name="statistics"),
]
