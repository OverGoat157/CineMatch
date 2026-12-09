"""Admin: права, защита связей, статусы, slug и вычисляемое поле."""
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import Client
from django.urls import reverse

from catalog.models import Movie, Viewer
from reviews.models import Rating

User = get_user_model()

pytestmark = pytest.mark.django_db


def test_slug_and_generated_field(client):
    movie = Movie.objects.get(pk=1)
    assert client.get(movie.get_absolute_url()).status_code == 200
    assert client.get('/movies/film/missing/').status_code == 404
    assert movie.is_long is True
    slug = movie.slug
    movie.duration = 120
    movie.title = 'Новое название'
    movie.save()
    movie.refresh_from_db()
    assert movie.slug == slug
    assert movie.is_long is False
    assert client.get(reverse('catalog:detail', args=[1])).status_code == 200


def test_status_querysets_and_statistics(client):
    original = Rating.objects.get(pk=1)
    original.status = Rating.Status.ARCHIVED
    original.save()
    Rating.objects.create(movie_id=2, user_id=1, score=8)
    Rating.objects.create(
        movie_id=5, user_id=1, score=7, status=Rating.Status.CANCELLED,
    )
    assert Rating.objects.active().count() == 1
    assert Rating.objects.cancelled().count() == 1
    assert Rating.objects.archived().count() == 1
    assert Rating.objects.for_date(original.reviewed_on).count() == 3
    summary = client.get('/statistics/').context['rating_summary']
    assert summary == {'active': 1, 'cancelled': 1, 'archived': 1}
    recommended = client.get('/movies/recommendations/?user_id=1')
    assert set(m.pk for m in recommended.context['movies']) == {1, 5}


def test_admin_lists_search_filter_and_protected_delete(client, admin_user):
    client.force_login(admin_user)
    for model in ['catalog_movie', 'catalog_viewer', 'reviews_rating']:
        assert client.get(
            reverse(f'admin:{model}_changelist')).status_code == 200
    response = client.get(
        '/admin/reviews/rating/?q=АЛЕКСЕЙ&status__exact=active')
    assert len(response.context['cl'].result_list) == 1
    response = client.get('/admin/catalog/movie/1/delete/')
    assert response.context['protected']


def test_staff_read_permissions_do_not_allow_writes(client):
    group = Group.objects.create(name='Наблюдатели')
    group.permissions.set(Permission.objects.filter(
        codename__startswith='view_',
        content_type__app_label__in=['catalog', 'reviews'],
    ))
    observer = User.objects.create_user('observer', is_staff=True)
    observer.groups.add(group)
    client.force_login(observer)
    assert client.get('/admin/catalog/movie/').status_code == 200
    assert client.get('/admin/catalog/movie/add/').status_code == 403
    assert client.post('/admin/catalog/movie/1/change/', {
        'title': 'Взлом',
    }).status_code == 403
    assert not Movie.objects.filter(title='Взлом').exists()


def test_anonymous_admin_redirects_to_login(db):
    response = Client().get('/admin/')
    assert response.status_code == 302
    assert '/admin/login/' in response.url


def test_admin_activation_skips_duplicate(client, admin_user):
    client.force_login(admin_user)
    duplicate = Rating.objects.create(
        movie_id=1, user_id=1, score=8, status=Rating.Status.CANCELLED,
    )
    response = client.post('/admin/reviews/rating/', {
        'action': 'activate_selected', '_selected_action': [duplicate.pk],
    }, follow=True)
    assert response.status_code == 200
    duplicate.refresh_from_db()
    assert duplicate.status == Rating.Status.CANCELLED
    assert Rating.objects.active().filter(movie_id=1, user_id=1).count() == 1


def test_multi_field_search_uses_linked_viewer(client):
    response = client.get('/ratings/?q=АЛЕКСЕЙ&sort=movie&status=active')
    assert [r.pk for r in response.context['ratings']] == [1]
    assert Viewer.objects.get(pk=1).name_search == 'алексей'
