"""Статусы оценки, переиспользуемый QuerySet и правила предметной области."""
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class RatingQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=Rating.Status.ACTIVE)

    def cancelled(self):
        return self.filter(status=Rating.Status.CANCELLED)

    def archived(self):
        return self.filter(status=Rating.Status.ARCHIVED)

    def for_date(self, date):
        return self.filter(reviewed_on=date)

    def with_related(self):
        return self.select_related("movie", "user")


class Rating(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Активная"
        CANCELLED = "cancelled", "Отменена"
        ARCHIVED = "archived", "Архивная"

    movie = models.ForeignKey(
        "catalog.Movie", on_delete=models.PROTECT,
        related_name="ratings", verbose_name="фильм",
    )
    user = models.ForeignKey(
        "catalog.Viewer", on_delete=models.PROTECT,
        related_name="ratings", verbose_name="зритель",
    )
    score = models.PositiveSmallIntegerField(
        "оценка", validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Введите целое число от 1 до 10.",
    )
    status = models.CharField(
        "статус", max_length=12, choices=Status.choices, default=Status.ACTIVE,
    )
    reviewed_on = models.DateField(
        "дата просмотра", default=timezone.localdate,
        help_text="Дата не может быть в будущем или раньше года выпуска.",
    )
    objects = RatingQuerySet.as_manager()

    class Meta:
        verbose_name = "оценка"
        verbose_name_plural = "оценки"
        ordering = ["-reviewed_on", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(score__gte=1, score__lte=10),
                name="rating_score_range",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=[
                    "active", "cancelled", "archived",
                ]), name="rating_valid_status",
            ),
            models.UniqueConstraint(
                fields=["movie", "user"],
                condition=models.Q(status="active"),
                name="one_active_rating_orm",
                violation_error_message=(
                    "У зрителя уже есть активная оценка этого фильма."
                ),
            ),
        ]

    def __str__(self):
        return f"{self.user} → {self.movie}: {self.score}/10"

    def get_absolute_url(self):
        return reverse("reviews:detail", args=[self.pk])

    @property
    def is_cancelled(self):
        return self.status == self.Status.CANCELLED

    def cancel(self):
        if self.status == self.Status.ACTIVE:
            self.status = self.Status.CANCELLED
            self.save(update_fields=["status"])

    def clean(self):
        super().clean()
        if self.reviewed_on and self.reviewed_on > timezone.localdate():
            raise ValidationError({"reviewed_on": "Дата просмотра в будущем."})
        if self.movie_id and self.reviewed_on \
                and self.reviewed_on.year < self.movie.year:
            raise ValidationError({
                "reviewed_on": "Дата просмотра раньше года выпуска фильма.",
            })
