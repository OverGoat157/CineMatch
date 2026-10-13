"""Главная страница и общий HTML-каркас ПР5."""

from django.http import HttpRequest, HttpResponse
from django.urls import reverse
from django.utils.html import format_html


def page(title: str, content: str) -> HttpResponse:
    """Собрать HTML-ответ. В ПР6 заменяется базовым шаблоном."""
    html = format_html(
        '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>{} — CineMatch</title>'
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/'
        'bootstrap@5.3.3/dist/css/bootstrap.min.css">'
        '</head><body class="bg-light"><nav class="container py-3">'
        '<a href="{}">CineMatch</a> · <a href="{}">Фильмы</a> · '
        '<a href="{}">Оценки</a></nav><main class="container">'
        '<h1>{}</h1>{}</main></body></html>',
        title,
        reverse("homepage:index"),
        reverse("catalog:list"),
        reverse("reviews:list"),
        title,
        content,
    )
    return HttpResponse(html)


def index(request: HttpRequest) -> HttpResponse:
    return page(
        "CineMatch — кино на ваш вкус",
        format_html(
            '<p>Сервис подбора фильмов по вашим предпочтениям.</p>'
            '<p><a class="btn btn-primary" href="{}">Открыть каталог</a></p>',
            reverse("catalog:list"),
        ),
    )


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    response = page(
        "Страница не найдена",
        format_html('<p><a href="{}">На главную</a></p>',
                    reverse("homepage:index")),
    )
    response.status_code = 404
    return response
