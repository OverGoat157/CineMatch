"""Класс Rating, оценки пользователей и рекомендации."""

from random import randint

from .movies import Movie, sort_movies
from .users import User


class Rating:
    """Оценка фильма пользователем. Связывает Movie и User."""

    def __init__(
        self,
        rating_id: int,
        movie: Movie,
        user: User,
        score: int,
    ) -> None:
        """Создать активную оценку."""
        self.id = rating_id
        self.movie = movie
        self.user = user
        self.score = score
        self.is_cancelled = False

    @staticmethod
    def validate_score(score: int) -> bool:
        """Проверить, что оценка лежит в диапазоне от 1 до 10."""
        return 1 <= score <= 10

    def cancel(self) -> None:
        """Отменить оценку, не удаляя её из коллекции."""
        self.is_cancelled = True

    def __str__(self) -> str:
        """Вернуть описание оценки с учётом её состояния."""
        status = "отменена" if self.is_cancelled else "активна"
        return (
            f"{self.id}. {self.user.name} — {self.movie.title}: "
            f"{self.score}/10 ({status})"
        )


def find_active_rating(
    ratings: list[Rating],
    movie: Movie,
    user: User,
) -> Rating | None:
    """Найти активную оценку фильма данным пользователем."""
    for rating in ratings:
        if (
            rating.movie is movie
            and rating.user is user
            and not rating.is_cancelled
        ):
            return rating
    return None


def rate_movie(
    ratings: list[Rating],
    movie: Movie,
    user: User,
    score: int,
) -> Rating:
    """Поставить фильму оценку от имени пользователя.

    Повторная активная оценка и оценка вне диапазона вызывают ValueError.
    """
    if not Rating.validate_score(score):
        raise ValueError("Оценка должна быть от 1 до 10")
    if find_active_rating(ratings, movie, user) is not None:
        raise ValueError("Фильм уже оценён этим пользователем")
    rating_id = max((rating.id for rating in ratings), default=0) + 1
    rating = Rating(rating_id, movie, user, score)
    ratings.append(rating)
    return rating


def cancel_rating(ratings: list[Rating], movie: Movie, user: User) -> bool:
    """Отменить активную оценку. Вернуть True, если она была."""
    rating = find_active_rating(ratings, movie, user)
    if rating is None:
        return False
    rating.cancel()
    return True


def recommend_movies(
    movies: list[Movie],
    ratings: list[Rating],
    user: User,
) -> list[Movie]:
    """Подобрать пользователю неоценённые подходящие фильмы."""
    suitable = [
        movie
        for movie in movies
        if find_active_rating(ratings, movie, user) is None
        and user.likes(movie)
    ]
    return sort_movies(suitable)


def get_evening_advice() -> str:
    """Вернуть случайный совет на вечер (функция из ПР1)."""
    dice = randint(1, 6)
    if dice > 3:
        return "Совет: сегодня отличный вечер для кино"
    return "Совет: лучше отложить просмотр на выходные"


def show_ratings(ratings: list[Rating]) -> None:
    """Вывести все оценки, включая отменённые."""
    if not ratings:
        print("Оценок нет")
    for rating in ratings:
        print(rating)
