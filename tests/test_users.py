from models import Movie, User
from models.users import RECOMMENDED, add_user, find_user_by_id


def test_user_creation():
    user = User(1, "Алексей", "Фантастика", 8.0)
    assert user.id == 1
    assert user.name == "Алексей"
    assert user.favorite_genre == "Фантастика"
    assert user.min_rating == 8.0


def test_user_from_data():
    data = {
        "id": 2,
        "name": "Мария",
        "favorite_genre": "Драма",
        "min_rating": 7.5,
    }
    user = User.from_data(data)
    assert user.id == 2
    assert user.name == "Мария"


def test_user_str():
    user = User(1, "Алексей", "Фантастика", 8.0)
    assert str(user) == (
        "1. Алексей (любимый жанр: Фантастика, рейтинг от 8.0)"
    )


def test_get_recommendation_verdicts():
    user = User(1, "Алексей", "Фантастика", 8.0)
    good = Movie(1, "Матрица", "Фантастика", 1999, 8.7, 136)
    partial = Movie(2, "Пятый элемент", "Фантастика", 1997, 7.6, 126)
    bad = Movie(3, "Комедия", "Комедия", 2000, 5.0, 90)
    assert user.get_recommendation(good) == RECOMMENDED
    assert user.get_recommendation(partial).startswith("Можно посмотреть")
    assert user.get_recommendation(bad) == "Не рекомендуем"
    assert user.likes(good)
    assert not user.likes(partial)


def test_add_and_find_user():
    users = []
    user = add_user(users, "Мария", "Драма", 7.5)
    assert user.id == 1
    assert find_user_by_id(users, 1) is user
    assert find_user_by_id(users, 2) is None
