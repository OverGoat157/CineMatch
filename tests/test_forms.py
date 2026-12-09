"""ПР11: реальные POST-запросы, ошибки форм, CSRF и загрузка постера."""
from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import Client, override_settings
from django.utils import timezone
from PIL import Image

from catalog.forms import MovieForm
from catalog.models import Movie
from reviews.forms import RatingFilterForm, RatingForm
from reviews.models import Rating

pytestmark = pytest.mark.django_db


def rating_data(**changes):
    data = {'movie': 2, 'user': 1, 'score': 8,
            'reviewed_on': timezone.localdate().isoformat()}
    return {**data, **changes}


def image_file():
    content = BytesIO()
    Image.new('RGB', (40, 60), '#243b55').save(content, format='PNG')
    return SimpleUploadedFile('poster.png', content.getvalue(), 'image/png')


def test_form_binding_and_cleaned_data(orm_data):
    assert not RatingForm().is_bound
    form = RatingForm(rating_data())
    assert form.is_bound and form.is_valid()
    assert form.cleaned_data['movie'].pk == 2
    assert form.cleaned_data['reviewed_on'] == timezone.localdate()
    assert not RatingFilterForm({'reviewed_on': 'wrong'}).is_valid()


def test_create_rating_redirects_and_cannot_change_status(client):
    response = client.post('/ratings/add/', rating_data(status='archived'))
    assert response.status_code == 302
    rating = Rating.objects.get(movie_id=2, user_id=1)
    assert rating.status == Rating.Status.ACTIVE
    assert response.url == rating.get_absolute_url()
    assert client.get(response.url).status_code == 200


@pytest.mark.parametrize('changes, field', [
    ({'score': 11}, 'score'), ({'score': ''}, 'score'),
    ({'movie': 999999}, 'movie'),
    ({'reviewed_on': 'wrong'}, 'reviewed_on'),
    ({'reviewed_on': '1900-01-01'}, 'reviewed_on'),
])
def test_invalid_post_shows_errors_and_saves_nothing(client, changes, field):
    response = client.post('/ratings/add/', rating_data(**changes))
    assert response.status_code == 200
    assert field in response.context['form'].errors
    assert Rating.objects.count() == 1


def test_future_date_is_rejected(client):
    future = timezone.localdate() + timedelta(days=1)
    response = client.post('/ratings/add/', rating_data(reviewed_on=future))
    assert 'reviewed_on' in response.context['form'].errors
    assert Rating.objects.count() == 1


def test_duplicate_active_rating_is_common_error(client):
    response = client.post('/ratings/add/', rating_data(movie=1))
    assert '__all__' in response.context['form'].errors
    assert Rating.objects.count() == 1
    assert 'уже есть активная' in response.content.decode()


def test_edit_ignores_itself_and_updates_same_row(client):
    response = client.post('/ratings/1/edit/', rating_data(movie=1, score=7))
    assert response.status_code == 302
    assert Rating.objects.count() == 1
    assert Rating.objects.get(pk=1).score == 7


def test_edit_cannot_collide_with_another_active_row(client):
    other = Rating.objects.create(movie_id=2, user_id=1, score=8)
    response = client.post(f'/ratings/{other.pk}/edit/', rating_data(movie=1))
    assert '__all__' in response.context['form'].errors
    other.refresh_from_db()
    assert other.movie_id == 2


def test_cancellation_is_post_only_keeps_history_and_allows_new_rating(client):
    assert client.get('/ratings/1/cancel/').status_code == 405
    assert Rating.objects.get(pk=1).status == Rating.Status.ACTIVE
    assert client.post('/ratings/1/cancel/').status_code == 302
    original = Rating.objects.get(pk=1)
    assert original.status == Rating.Status.CANCELLED
    assert client.get('/ratings/1/edit/').status_code == 404
    assert client.post('/ratings/1/cancel/').status_code == 302
    response = client.post('/ratings/add/', rating_data(movie=1))
    assert response.status_code == 302
    assert Rating.objects.filter(movie_id=1, user_id=1).count() == 2
    assert Rating.objects.active().filter(movie_id=1, user_id=1).count() == 1


@pytest.mark.parametrize('url', [
    '/ratings/999999/edit/', '/ratings/999999/cancel/', '/movies/999999/edit/',
])
def test_missing_edit_and_cancel_return_404(client, url):
    assert client.post(url, {}).status_code == 404


def test_csrf_required_for_post(owner_account):
    browser = Client(enforce_csrf_checks=True, HTTP_HOST='localhost')
    browser.force_login(owner_account)
    assert browser.post('/ratings/add/', rating_data()).status_code == 403
    browser.get('/ratings/add/')
    token = browser.cookies['csrftoken'].value
    assert browser.post('/ratings/add/', {
        **rating_data(), 'csrfmiddlewaretoken': token,
    }).status_code == 302


def test_race_during_save_becomes_form_error(client):
    with patch('reviews.forms.RatingForm.save', side_effect=IntegrityError):
        response = client.post('/ratings/add/', rating_data())
    assert response.status_code == 200
    assert '__all__' in response.context['form'].errors
    assert Rating.objects.count() == 1


def test_filter_validates_fields_and_combines_them(client):
    response = client.get('/ratings/', {
        'q': 'ИНТЕР', 'movie': 1, 'user': 1, 'status': 'active',
        'reviewed_on': timezone.localdate().isoformat(), 'sort': 'score',
    })
    assert [r.pk for r in response.context['ratings']] == [1]
    response = client.get('/ratings/?reviewed_on=nonsense&movie=text')
    assert response.status_code == 400
    assert 'reviewed_on' in response.context['form'].errors
    assert 'movie' in response.context['form'].errors


def test_movie_poster_upload_preserve_and_clear(client, tmp_path):
    with override_settings(MEDIA_ROOT=tmp_path):
        response = client.post('/movies/add/', {
            'title': 'Фильм с постером', 'genre': 'Драма', 'year': 2020,
            'rating': 8.2, 'duration': 110, 'poster': image_file(),
        })
        assert response.status_code == 302
        movie = Movie.objects.get(title='Фильм с постером')
        assert movie.poster.path.startswith(str(tmp_path))
        assert 'Постер фильма' in client.get(response.url).content.decode()
        original_path = movie.poster.name
        data = {'title': movie.title, 'genre': 'Драма', 'year': 2020,
                'rating': 8.2, 'duration': 120}
        assert client.post(
            f'/movies/{movie.pk}/edit/', data).status_code == 302
        movie.refresh_from_db()
        assert movie.poster.name == original_path
        assert movie.duration == 120
        response = client.post(f'/movies/{movie.pk}/edit/', {
            **data, 'poster-clear': 'on',
        })
        assert response.status_code == 302
        movie.refresh_from_db()
        assert not movie.poster


def test_fake_image_rejected_without_creating_movie(client, tmp_path):
    with override_settings(MEDIA_ROOT=tmp_path):
        response = client.post('/movies/add/', {
            'title': 'Поддельное изображение', 'year': 2020,
            'rating': 8, 'duration': 100,
            'poster': SimpleUploadedFile(
                'fake.png', b'not an image', 'image/png',
            ),
        })
        assert 'poster' in response.context['form'].errors
        assert Movie.objects.count() == 6


def test_poster_size_and_future_release_validation():
    file = image_file()
    file.size = 3 * 1024 * 1024
    form = MovieForm({
        'title': 'Тест', 'year': timezone.localdate().year + 1,
        'rating': 8, 'duration': 100,
    }, {'poster': file})
    assert not form.is_valid()
    assert 'poster' in form.errors and 'year' in form.errors
