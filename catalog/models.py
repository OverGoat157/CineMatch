"""Фильмы и зрители CineMatch (ORM-слой вместо SQL ПР7)."""

from uuid import uuid4

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify


class Movie(models.Model):
    title = models.CharField("название", max_length=200)
    genre = models.CharField("жанр", max_length=100, blank=True)
    year = models.PositiveIntegerField(
        "год выпуска", validators=[MinValueValidator(1888)],
    )
    rating = models.FloatField(
        "рейтинг каталога", default=0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    duration = models.PositiveIntegerField(
        "длительность, мин.", validators=[MinValueValidator(1)],
        help_text="Длительность фильма в минутах, не менее 1.",
    )
    poster = models.ImageField(
        "постер", upload_to="posters/%Y/%m/", blank=True,
    )
    slug = models.SlugField(
        "адрес", max_length=240, unique=True, blank=True, allow_unicode=True,
    )
    is_long = models.GeneratedField(
        verbose_name="от 150 минут",
        expression=models.Case(
            models.When(duration__gte=150, then=models.Value(True)),
            default=models.Value(False), output_field=models.BooleanField(),
        ),
        output_field=models.BooleanField(), db_persist=True,
    )
    title_search = models.CharField(max_length=200, editable=False, blank=True)
    genre_search = models.CharField(max_length=100, editable=False, blank=True)

    class Meta:
        verbose_name = "фильм"
        verbose_name_plural = "фильмы"
        ordering = ["-rating", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=0, rating__lte=10),
                name="movie_rating_range",
            ),
            models.CheckConstraint(
                condition=models.Q(year__gte=1888), name="movie_year_min",
            ),
            models.CheckConstraint(
                condition=models.Q(duration__gte=1), name="movie_duration_min",
            ),
        ]

    def __str__(self):
        return f"{self.title} ({self.year})"

    @property
    def age(self):
        return timezone.localdate().year - self.year

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title, allow_unicode=True)[:200] or "film"
            self.slug = f"{base}-{uuid4().hex[:12]}"
        self.title_search = self.title.casefold()
        self.genre_search = self.genre.casefold()
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {
                "title_search", "genre_search", "slug",
            }
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:detail_slug", kwargs={"slug": self.slug})


class Viewer(models.Model):
    """Профиль зрителя; прежние записи могут не иметь учётной записи."""

    account = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="viewer",
        verbose_name="учётная запись",
    )

    name = models.CharField("имя", max_length=100)
    name_search = models.CharField(
        max_length=100, editable=False, blank=True,
    )
    favorite_genre = models.CharField("любимый жанр", max_length=100)
    min_rating = models.FloatField(
        "минимальный рейтинг", default=0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )

    class Meta:
        verbose_name = "зритель"
        verbose_name_plural = "зрители"
        ordering = ["name", "id"]
        constraints = [models.CheckConstraint(
            condition=models.Q(min_rating__gte=0, min_rating__lte=10),
            name="viewer_min_rating_range",
        )]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.name_search = self.name.casefold()
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {
                "name_search",
            }
        super().save(*args, **kwargs)
