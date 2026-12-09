"""Пользователь AbstractUser с совместимой таблицей прежнего Django Auth."""

from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    class Meta(AbstractUser.Meta):
        db_table = "auth_user"
        swappable = "AUTH_USER_MODEL"

    @property
    def display_name(self):
        return self.first_name or self.username
