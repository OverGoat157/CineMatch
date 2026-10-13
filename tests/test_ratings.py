import pytest

from models import Movie, Rating, User
from models.ratings import (
    cancel_rating,
    find_active_rating,
    rate_movie,
    recommend_movies,
)


def make_objects():
    movie = Movie(1, "Матрица", "Фантастика", 1999, 8.7, 136)
    user = User(1, "Алексей", "Фантастика", 8.0)
    return movie, user


def test_rating_links_movie_and_user():
    movie, user = make_objects()
    rating = Rating(1, movie, user, 9)
    assert rating.movie is movie
    assert rating.user is user
    assert rating.score == 9
    assert not rating.is_cancelled


def test_rating_cancel_changes_state():
    movie, user = make_objects()
    rating = Rating(1, movie, user, 9)
    rating.cancel()
    assert rating.is_cancelled
    assert "отменена" in str(rating)


def test_rate_movie():
    movie, user = make_objects()
    ratings = []
    rating = rate_movie(ratings, movie, user, 9)
    assert find_active_rating(ratings, movie, user) is rating


def test_duplicate_active_rating_forbidden():
    movie, user = make_objects()
    ratings = []
    rate_movie(ratings, movie, user, 9)
    with pytest.raises(ValueError):
        rate_movie(ratings, movie, user, 7)


def test_cancelled_rating_allows_new_one():
    movie, user = make_objects()
    ratings = []
    rate_movie(ratings, movie, user, 9)
    assert cancel_rating(ratings, movie, user)
    rate_movie(ratings, movie, user, 7)
    assert len(ratings) == 2
    assert find_active_rating(ratings, movie, user).score == 7


def test_score_out_of_range():
    movie, user = make_objects()
    with pytest.raises(ValueError):
        rate_movie([], movie, user, 11)


def test_recommend_movies_skips_rated_and_unsuitable():
    user = User(1, "Алексей", "Драма", 8.0)
    movies = [
        Movie(1, "A", "Драма", 2000, 9.0, 100),
        Movie(2, "B", "Драма", 2000, 7.0, 100),
        Movie(3, "C", "Драма", 2000, 8.5, 100),
    ]
    ratings = []
    rate_movie(ratings, movies[0], user, 10)
    assert [m.id for m in recommend_movies(movies, ratings, user)] == [3]
