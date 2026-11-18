"""Целостность ORM, перенос данных и запросы без N+1."""
import sqlite3

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError

from catalog.models import Movie, Viewer
from cinematch.orm import recommendations_for, statistics_data
from reviews.models import Rating

pytestmark = pytest.mark.django_db


def test_import_preserves_ids_links_and_rejects_repeat(orm_data):
    assert (Movie.objects.count(), Viewer.objects.count(),
            Rating.objects.count()) == (6, 2, 1)
    rating = Rating.objects.select_related('movie', 'user').get(pk=1)
    assert rating.movie.title == 'Интерстеллар'
    assert rating.user.name == 'Алексей'
    with pytest.raises(CommandError, match='не пусты'):
        call_command('import_pr7')
    assert Movie.objects.count() == 6


def test_import_rolls_back_every_table(sql_database):
    with sqlite3.connect(sql_database) as connection:
        connection.execute('PRAGMA ignore_check_constraints=ON')
        connection.execute('UPDATE ratings SET score=99')
    with pytest.raises(CommandError):
        call_command('import_pr7', source=sql_database)
    assert not Movie.objects.exists()
    assert not Viewer.objects.exists()
    assert not Rating.objects.exists()


def test_crud_and_search_normalization():
    movie = Movie.objects.create(
        title='ТЕСТ', genre='ДРАМА', year=2020, rating=8, duration=100,
    )
    movie.title = 'НОВОЕ'
    movie.save(update_fields=['title'])
    movie.refresh_from_db()
    assert movie.title_search == 'новое'
    assert movie.genre_search == 'драма'
    movie.delete()
    assert not Movie.objects.exists()


def test_foreign_key_protection_and_reverse_relations(orm_data):
    movie = Movie.objects.get(pk=1)
    assert movie.ratings.get().user.ratings.count() == 1
    with pytest.raises(ProtectedError):
        movie.delete()


def test_database_prevents_duplicate_active_ratings(orm_data):
    with pytest.raises(IntegrityError), transaction.atomic():
        Rating.objects.create(movie_id=1, user_id=1, score=7)


@pytest.mark.parametrize('score', [0, 11])
def test_database_checks_score(orm_data, score):
    with pytest.raises(IntegrityError), transaction.atomic():
        Rating.objects.create(movie_id=2, user_id=1, score=score)


def test_cancelled_and_other_viewer_do_not_block_recommendations(orm_data):
    viewer = Viewer.objects.get(pk=1)
    original = Rating.objects.get(pk=1)
    original.status = Rating.Status.CANCELLED
    original.save()
    Rating.objects.create(movie_id=2, user_id=2, score=8)
    assert set(recommendations_for(viewer).values_list('id', flat=True)) == {
        1, 2, 5,
    }
    assert statistics_data()['active_count'] == 1


def test_related_rows_need_one_query(orm_data, django_assert_num_queries):
    with django_assert_num_queries(1):
        result = [
            (r.movie.title, r.user.name)
            for r in Rating.objects.select_related('movie', 'user')
        ]
    assert result == [('Интерстеллар', 'Алексей')]


@pytest.mark.parametrize('page', ['abc', '0', '9999'])
def test_invalid_page_falls_back_without_error(client, page):
    assert client.get('/movies/', {'page': page}).status_code == 200


def test_pagination_keeps_filters_and_sort(client):
    for number in range(8):
        Movie.objects.create(
            title=f'Тест {number}', genre='Тест', year=2020,
            rating=8, duration=100,
        )
    response = client.get('/movies/?q=Тест&genre=Тест&sort=year')
    assert response.context['page_obj'].paginator.count == 8
    assert len(response.context['movies']) == 5
    assert 'sort=year' in response.context['pagination_query']
    second = client.get('/movies/?q=Тест&genre=Тест&sort=year&page=2')
    assert len(second.context['movies']) == 3
