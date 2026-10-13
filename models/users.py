"""Класс User и функции работы с пользователями."""

from .movies import Movie

RECOMMENDED = "Рекомендуем: любимый жанр и высокий рейтинг"


class User:
    """Пользователь сервиса с предпочтениями."""

    def __init__(
        self,
        user_id: int,
        name: str,
        favorite_genre: str,
        min_rating: float,
    ) -> None:
        """Создать объект пользователя."""
        self.id = user_id
        self.name = name
        self.favorite_genre = favorite_genre
        self.min_rating = min_rating

    @classmethod
    def from_data(cls, data: dict) -> "User":
        """Создать пользователя из словаря, прочитанного из JSON."""
        return cls(
            data["id"],
            data["name"],
            data["favorite_genre"],
            data["min_rating"],
        )

    def get_recommendation(self, movie: Movie) -> str:
        """Вернуть вердикт, подходит ли фильм (логика из ПР1)."""
        genre_matches = movie.has_genre(self.favorite_genre)
        rating_is_high = movie.rating >= self.min_rating
        if genre_matches and rating_is_high:
            return RECOMMENDED
        elif genre_matches or rating_is_high:
            return "Можно посмотреть: совпало одно из условий"
        return "Не рекомендуем"

    def likes(self, movie: Movie) -> bool:
        """Проверить, полностью ли фильм подходит пользователю."""
        return self.get_recommendation(movie) == RECOMMENDED

    def __str__(self) -> str:
        """Вернуть строковое представление пользователя."""
        return (
            f"{self.id}. {self.name} (любимый жанр: {self.favorite_genre}, "
            f"рейтинг от {self.min_rating})"
        )


def add_user(
    users: list[User],
    name: str,
    favorite_genre: str,
    min_rating: float,
) -> User:
    """Создать пользователя со следующим id, добавить и вернуть."""
    user_id = max((user.id for user in users), default=0) + 1
    user = User(user_id, name, favorite_genre, min_rating)
    users.append(user)
    return user


def find_user_by_id(users: list[User], user_id: int) -> User | None:
    """Найти пользователя по идентификатору."""
    for user in users:
        if user.id == user_id:
            return user
    return None


def show_users(users: list[User]) -> None:
    """Вывести список пользователей."""
    if not users:
        print("Пользователей нет")
    for user in users:
        print(user)
