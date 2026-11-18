"""Оценка связывает фильм и зрителя; отмена сохраняет историю."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Rating(models.Model):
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
    )
    is_cancelled = models.BooleanField("отменена", default=False)

    class Meta:
        verbose_name = "оценка"
        verbose_name_plural = "оценки"
        ordering = ["-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(score__gte=1, score__lte=10),
                name="rating_score_range",
            ),
            models.UniqueConstraint(
                fields=["movie", "user"],
                condition=models.Q(is_cancelled=False),
                name="one_active_rating_orm",
            ),
        ]

    def __str__(self):
        return f"{self.user} → {self.movie}: {self.score}/10"
