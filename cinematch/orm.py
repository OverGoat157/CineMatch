"""Реальные выборки страниц: поиск, связи, рекомендации и статистика."""

from django.db.models import Avg, Count, F, Max, Min, Q, Sum

from catalog.models import Movie, Viewer
from reviews.models import Rating


def movie_search(query="", genre=""):
    movies = Movie.objects.all()
    if query:
        movies = movies.filter(title_search__contains=query.casefold())
    if genre:
        movies = movies.filter(genre_search=genre.casefold())
    return movies


def rating_search(query="", status="all"):
    ratings = Rating.objects.with_related()
    if status != "all":
        ratings = ratings.filter(status=status)
    if query:
        ratings = ratings.filter(
            Q(movie__title_search__contains=query.casefold())
            | Q(user__name_search__contains=query.casefold()),
        )
    return ratings


def recommendations_for(viewer):
    rated_ids = Rating.objects.active().filter(
        user=viewer).values_list("movie_id", flat=True)
    return Movie.objects.filter(
        genre_search=viewer.favorite_genre.casefold(),
        rating__gte=viewer.min_rating,
    ).exclude(pk__in=rated_ids)


def statistics_data(min_count=0):
    active = Q(ratings__status=Rating.Status.ACTIVE)
    return {
        "movie_count": Movie.objects.count(),
        "rating_count": Rating.objects.count(),
        "active_count": Rating.objects.active().count(),
        "genre_stats": Movie.objects.order_by().values("genre").annotate(
            movie_count=Count("id"), avg_rating=Avg("rating"),
        ).order_by("genre"),
        "movie_stats": Movie.objects.annotate(
            rating_count=Count("ratings", filter=active),
            avg_score=Avg("ratings__score", filter=active),
        ).filter(rating_count__gte=min_count).order_by("-rating_count", "id"),
        "user_stats": Viewer.objects.annotate(
            rating_count=Count("ratings", filter=active),
            avg_score=Avg("ratings__score", filter=active),
        ).order_by("-rating_count", "id"),
        "rating_summary": Rating.objects.aggregate(
            active=Count("id", filter=Q(status=Rating.Status.ACTIVE)),
            cancelled=Count("id", filter=Q(status=Rating.Status.CANCELLED)),
            archived=Count("id", filter=Q(status=Rating.Status.ARCHIVED)),
        ),
        "recent_ratings": Rating.objects.active().annotate(
            movie_title=F("movie__title"), user_name=F("user__name"),
        ).values(
            "id", "score", "movie_title", "user_name",
        ).order_by("-id")[:5],
        "catalog_summary": Movie.objects.aggregate(
            min_year=Min("year"), max_year=Max("year"),
            total_duration=Sum("duration"), avg_rating=Avg("rating"),
        ),
    }
