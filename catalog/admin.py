from django.contrib import admin

from reviews.admin import RatingInline
from .models import Movie, Viewer


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    def get_search_results(self, request, queryset, search_term):
        # SQLite не умеет менять регистр кириллицы: нормализуем сами.
        return super().get_search_results(
            request, queryset, search_term.casefold(),
        )

    list_display = ("id", "title", "genre", "year", "rating", "is_long")
    list_filter = ("genre", "year", "is_long")
    search_fields = ("title_search", "genre_search")
    ordering = ("title", "id")
    list_per_page = 20
    readonly_fields = ("id", "slug", "is_long")
    inlines = (RatingInline,)
    fieldsets = (
        ("Фильм", {"fields": ("id", "title", "genre", "year", "poster")}),
        ("Параметры", {"fields": ("rating", "duration", "is_long")}),
        ("Адрес", {"fields": ("slug",), "classes": ("collapse",)}),
    )


@admin.register(Viewer)
class ViewerAdmin(admin.ModelAdmin):
    def get_search_results(self, request, queryset, search_term):
        # SQLite не умеет менять регистр кириллицы: нормализуем сами.
        return super().get_search_results(
            request, queryset, search_term.casefold(),
        )

    list_display = ("id", "name", "favorite_genre", "min_rating")
    search_fields = ("name_search",)
    list_filter = ("favorite_genre",)
    ordering = ("name", "id")
    readonly_fields = ("id",)
    inlines = (RatingInline,)


admin.site.site_header = "CineMatch — управление каталогом"
admin.site.site_title = "CineMatch Admin"
admin.site.index_title = "Фильмы, зрители и оценки"
