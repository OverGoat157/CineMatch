from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from .models import Rating


class RatingInline(admin.TabularInline):
    model = Rating
    extra = 0
    fields = ("movie", "user", "score", "reviewed_on", "status")
    autocomplete_fields = ("movie", "user")
    show_change_link = True
    can_delete = False


@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    def get_search_results(self, request, queryset, search_term):
        # SQLite не умеет менять регистр кириллицы: нормализуем сами.
        return super().get_search_results(
            request, queryset, search_term.casefold(),
        )

    list_display = (
        "id", "movie", "user", "score", "reviewed_on", "status",
    )
    list_filter = ("status", "reviewed_on", "movie__genre")
    search_fields = ("movie__title_search", "user__name_search")
    ordering = ("-reviewed_on", "-id")
    list_per_page = 20
    list_select_related = ("movie", "user")
    autocomplete_fields = ("movie", "user")
    readonly_fields = ("id",)
    date_hierarchy = "reviewed_on"
    actions = ("cancel_selected", "archive_selected", "activate_selected")

    @admin.action(description="Отменить выбранные оценки")
    def cancel_selected(self, request, queryset):
        count = queryset.active().update(status=Rating.Status.CANCELLED)
        self.message_user(request, f"Отменено оценок: {count}")

    @admin.action(description="Перенести выбранные оценки в архив")
    def archive_selected(self, request, queryset):
        count = queryset.update(status=Rating.Status.ARCHIVED)
        self.message_user(request, f"В архив перенесено: {count}")

    @admin.action(description="Активировать оценки без конфликтов")
    def activate_selected(self, request, queryset):
        success = conflicts = 0
        for rating in queryset.select_related("movie", "user"):
            try:
                with transaction.atomic():
                    rating.status = Rating.Status.ACTIVE
                    rating.full_clean()
                    rating.save(update_fields=["status"])
                success += 1
            except (ValidationError, IntegrityError):
                conflicts += 1
        self.message_user(
            request, f"Активировано: {success}; пропущено: {conflicts}",
            level=messages.WARNING if conflicts else messages.SUCCESS,
        )
