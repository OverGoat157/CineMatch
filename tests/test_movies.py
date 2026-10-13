from models import Movie
from models.movies import (
    add_movie,
    filter_movies_by_genre,
    find_movie_by_id,
    find_movies,
    sort_movies,
)


def make_movies():
    movies = []
    add_movie(movies, "Интерстеллар", "Фантастика", 2014, 8.6, 169)
    add_movie(movies, "Побег из Шоушенка", "Драма", 1994, 9.3, 142)
    add_movie(movies, "Матрица", "Фантастика", 1999, 8.7, 136)
    return movies


def test_movie_creation():
    movie = Movie(1, "Матрица", "Фантастика", 1999, 8.7, 136)
    assert movie.id == 1
    assert movie.title == "Матрица"
    assert movie.genre == "Фантастика"
    assert movie.duration == 136


def test_movie_str_contains_card_fields():
    movie = Movie(1, "Матрица", "Фантастика", 1999, 8.7, 136)
    text = str(movie)
    assert "Матрица (1999)" in text
    assert "2 ч 16 мин" in text


def test_movie_has_genre_ignores_case():
    movie = Movie(1, "Матрица", "Фантастика", 1999, 8.7, 136)
    assert movie.has_genre("фантастика")
    assert not movie.has_genre("Драма")


def test_add_movie_assigns_next_id():
    movies = make_movies()
    movie = add_movie(movies, "Начало", "Фантастика", 2010, 8.8, 148)
    assert movie.id == 4
    assert find_movie_by_id(movies, 4) is movie


def test_find_movies_ignores_case():
    movies = make_movies()
    assert [m.title for m in find_movies(movies, "матрица")] == ["Матрица"]


def test_filter_movies_by_genre():
    movies = make_movies()
    titles = [m.title for m in filter_movies_by_genre(movies, "Драма")]
    assert titles == ["Побег из Шоушенка"]


def test_sort_movies_by_rating_desc():
    movies = make_movies()
    assert [m.rating for m in sort_movies(movies)] == [9.3, 8.7, 8.6]
