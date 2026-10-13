"""Класс Movie и функции работы с каталогом фильмов."""

from datetime import date
from typing import Iterator


class Movie:
    """Фильм из каталога."""

    def __init__(
        self,
        movie_id: int,
        title: str,
        genre: str,
        year: int,
        rating: float,
        duration: int,
    ) -> None:
        """Создать объект фильма."""
        self.id = movie_id
        self.title = title
        self.genre = genre
        self.year = year
        self.rating = rating
        self.duration = duration

    @classmethod
    def from_data(cls, data: dict) -> "Movie":
        """Создать фильм из словаря, прочитанного из JSON."""
        return cls(
            data["id"],
            data["title"],
            data["genre"],
            data["year"],
            data["rating"],
            data["duration"],
        )

    def has_genre(self, genre: str) -> bool:
        """Проверить, относится ли фильм к жанру (без учёта регистра)."""
        return self.genre.lower() == genre.lower()

    def get_age(self) -> int:
        """Вернуть возраст фильма в годах."""
        return date.today().year - self.year

    def __str__(self) -> str:
        """Вернуть карточку фильма (сценарий из ПР1)."""
        hours, minutes = divmod(self.duration, 60)
        return (
            f"{self.id}. {self.title} ({self.year}), "
            f"жанр: {self.genre}, рейтинг: {self.rating}, "
            f"{hours} ч {minutes} мин, фильму {self.get_age()} лет"
        )


def add_movie(
    movies: list[Movie],
    title: str,
    genre: str,
    year: int,
    rating: float,
    duration: int,
) -> Movie:
    """Создать фильм со следующим id, добавить в каталог и вернуть."""
    movie_id = max((movie.id for movie in movies), default=0) + 1
    movie = Movie(movie_id, title, genre, year, rating, duration)
    movies.append(movie)
    return movie


def find_movie_by_id(movies: list[Movie], movie_id: int) -> Movie | None:
    """Найти фильм по идентификатору."""
    for movie in movies:
        if movie.id == movie_id:
            return movie
    return None


def find_movies(movies: list[Movie], query: str) -> list[Movie]:
    """Найти фильмы, в названии которых есть подстрока query."""
    query = query.lower()
    return [movie for movie in movies if query in movie.title.lower()]


def filter_movies_by_genre(
    movies: list[Movie],
    genre: str,
) -> Iterator[Movie]:
    """Генератор фильмов заданного жанра."""
    for movie in movies:
        if movie.has_genre(genre):
            yield movie


def sort_movies(movies: list[Movie], key: str = "rating") -> list[Movie]:
    """Вернуть фильмы, отсортированные по атрибуту key по убыванию."""
    return sorted(movies, key=lambda movie: getattr(movie, key), reverse=True)


def count_by_genre(movies: list[Movie]) -> dict[str, int]:
    """Посчитать количество фильмов в каждом жанре."""
    stats: dict[str, int] = {}
    for movie in movies:
        stats[movie.genre] = stats.get(movie.genre, 0) + 1
    return stats


def show_movies(movies: list[Movie]) -> None:
    """Вывести карточки фильмов."""
    if not movies:
        print("Фильмов нет")
    for movie in movies:
        print(movie)
