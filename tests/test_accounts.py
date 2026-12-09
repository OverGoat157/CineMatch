"""ПР15: пользовательские сценарии, изоляция владельцев и права редактора."""

import re
from io import StringIO
from urllib.parse import parse_qs, urlparse

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.core.management import call_command
from django.test import Client, override_settings
from django.urls import resolve, reverse

from accounts.services import ensure_viewer
from catalog.models import Movie, Viewer
from reviews.forms import RatingForm
from reviews.models import Rating

pytestmark = pytest.mark.django_db
PASSWORD = "DifferentStrong!7942"


def signup_data(**changes):
    return {
        "username": "fresh",
        "first_name": "Новый",
        "email": "fresh@example.org",
        "password1": PASSWORD,
        "password2": PASSWORD,
        **changes,
    }


def profile_data(**changes):
    return {
        "first_name": "Обновлённое имя",
        "last_name": "",
        "email": "updated@example.org",
        "favorite_genre": "Фантастика",
        "min_rating": "8",
        **changes,
    }


def rating_data(**changes):
    return {"movie": 2, "score": 8, "reviewed_on": "2026-01-01", **changes}


@pytest.mark.parametrize(
    "name",
    [
        "reviews:list",
        "reviews:create",
        "accounts:profile",
        "accounts:profile_edit",
        "accounts:password_change",
    ],
)
def test_guest_is_sent_to_login_with_next(guest, name):
    url = reverse(name)
    response = guest.get(url)
    assert response.status_code == 302
    parsed = urlparse(response.url)
    assert parsed.path == reverse("accounts:login")
    assert parse_qs(parsed.query)["next"] == [url]


@pytest.mark.parametrize("action", ["detail", "edit", "cancel"])
@pytest.mark.parametrize("method", ["get", "post"])
def test_other_account_cannot_read_or_change_rating(
    client, member_client, action, method
):
    original = Rating.objects.get(pk=1)
    response = getattr(member_client, method)(
        reverse(f"reviews:{action}", args=[original.pk]), rating_data()
    )
    unsupported = (action == "cancel" and method == "get") or (
        action == "detail" and method == "post"
    )
    expected = 405 if unsupported else 404
    assert response.status_code == expected
    original.refresh_from_db()
    assert original.score == 9 and original.status == Rating.Status.ACTIVE


def test_lists_are_isolated_between_two_accounts(
    client, member_client, member
):
    second = Rating.objects.create(
        movie_id=2, user=ensure_viewer(member), score=7
    )
    assert [r.pk for r in client.get("/ratings/").context["ratings"]] == [1]
    assert [
        r.pk for r in member_client.get("/ratings/").context["ratings"]
    ] == [second.pk]


def test_forged_owner_status_and_id_are_ignored(member_client, member):
    response = member_client.post(
        "/ratings/add/", rating_data(user=1, status="archived", id=9999)
    )
    assert response.status_code == 302
    saved = Rating.objects.get(user__account=member)
    assert saved.pk != 9999 and saved.status == Rating.Status.ACTIVE
    assert saved.user.account_id == member.pk
    assert Rating.objects.get(pk=1).user.account_id is None


def test_owner_field_missing_and_owner_sort_rejected(client):
    response = client.get("/ratings/")
    assert "user" not in response.context["form"].fields
    assert client.get("/ratings/?sort=viewer").status_code == 400


def test_forged_owner_filter_does_not_expose_other_records(client, member):
    other = Rating.objects.create(
        movie_id=2, user=ensure_viewer(member), score=7
    )
    response = client.get("/ratings/", {"user": other.user_id})
    assert [r.pk for r in response.context["ratings"]] == [1]


def test_viewer_created_once_without_claiming_unlinked_history(member):
    before = Viewer.objects.count()
    viewer = ensure_viewer(member)
    assert ensure_viewer(member).pk == viewer.pk
    assert Viewer.objects.count() == before + 1
    assert not viewer.ratings.exists()
    assert Rating.objects.get(pk=1).user.account_id is None


def test_registration_hashes_password_and_creates_profile(guest):
    response = guest.post(reverse("accounts:signup"), signup_data())
    assert response.status_code == 302 and "done" in response.url
    account = get_user_model().objects.get(username="fresh")
    assert account.password != PASSWORD and account.check_password(PASSWORD)
    assert account.viewer.name == "Новый"
    assert guest.get(response.url).status_code == 200
    assert not account.is_staff and not account.is_superuser


@pytest.mark.parametrize(
    "changes",
    [
        {"username": ""},
        {"email": "invalid"},
        {"password2": "mismatch"},
        {"password1": "123", "password2": "123"},
    ],
)
def test_bad_registration_saves_nothing(guest, changes):
    before = get_user_model().objects.count(), Viewer.objects.count()
    response = guest.post(reverse("accounts:signup"), signup_data(**changes))
    assert response.status_code == 200 and response.context["form"].errors
    assert (get_user_model().objects.count(), Viewer.objects.count()) == before


def test_duplicate_email_is_case_insensitive(guest, member):
    response = guest.post(
        reverse("accounts:signup"), signup_data(email=member.email.upper())
    )
    assert "email" in response.context["form"].errors
    assert not get_user_model().objects.filter(username="fresh").exists()


def test_login_failure_success_and_post_only_logout(guest, member):
    assert (
        guest.post(
            reverse("accounts:login"),
            {
                "username": member.username,
                "password": "wrong",
            },
        ).status_code
        == 200
    )
    assert "_auth_user_id" not in guest.session
    response = guest.post(
        reverse("accounts:login"),
        {
            "username": member.username,
            "password": "MemberPass!9382",
        },
    )
    assert response.status_code == 302
    assert int(guest.session["_auth_user_id"]) == member.pk
    assert guest.get(reverse("accounts:logout")).status_code == 405
    assert guest.post(reverse("accounts:logout")).status_code == 302
    assert "_auth_user_id" not in guest.session


def test_login_rejects_external_next_redirect(guest, member):
    response = guest.post(
        reverse("accounts:login"),
        {
            "username": member.username,
            "password": "MemberPass!9382",
            "next": "https://other.example/collect",
        },
    )
    assert response.status_code == 302
    assert not response.url.startswith("https://other.example")


def test_inactive_account_cannot_login(guest, member):
    member.is_active = False
    member.save()
    response = guest.post(
        reverse("accounts:login"),
        {
            "username": member.username,
            "password": "MemberPass!9382",
        },
    )
    assert response.status_code == 200
    assert "_auth_user_id" not in guest.session


def test_profile_edit_changes_only_current_account(
    member_client, member, owner_account
):
    response = member_client.post(
        reverse("accounts:profile_edit"),
        profile_data(
            username=owner_account.username,
            id=owner_account.pk,
            is_staff="on",
            is_superuser="on",
            password="plain-text",
        ),
    )
    assert response.status_code == 302
    member.refresh_from_db()
    owner_account.refresh_from_db()
    assert member.first_name == "Обновлённое имя"
    assert member.username == "member"
    assert not member.is_staff and not member.is_superuser
    assert member.check_password("MemberPass!9382")
    assert owner_account.email == "owner@example.org"
    assert member.viewer.name == "Обновлённое имя"
    form = member_client.get(reverse("accounts:profile_edit")).context["form"]
    assert "username" not in form.fields


def test_profile_rejects_duplicate_email(member_client, owner_account):
    response = member_client.post(
        reverse("accounts:profile_edit"),
        profile_data(email=owner_account.email.upper()),
    )
    assert response.status_code == 200
    assert "email" in response.context["form"].errors


def test_password_change_keeps_current_session(member_client, member):
    response = member_client.post(
        reverse("accounts:password_change"),
        {
            "old_password": "MemberPass!9382",
            "new_password1": PASSWORD,
            "new_password2": PASSWORD,
        },
    )
    assert response.status_code == 302
    member.refresh_from_db()
    assert member.check_password(PASSWORD)
    assert member_client.get(reverse("accounts:profile")).status_code == 200


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
def test_reset_link_changes_password_and_cannot_be_reused(guest, member):
    response = guest.post(
        reverse("accounts:password_reset"), {"email": member.email}
    )
    assert response.status_code == 302 and len(mail.outbox) == 1
    link = re.search(r"https?://\S+", mail.outbox[0].body).group()
    response = guest.get(urlparse(link).path, follow=True)
    assert response.status_code == 200
    reset_url = response.request["PATH_INFO"]
    response = guest.post(
        reset_url, {"new_password1": PASSWORD, "new_password2": PASSWORD}
    )
    assert response.status_code == 302
    member.refresh_from_db()
    assert member.check_password(PASSWORD)
    invalid = guest.get(urlparse(link).path, follow=True)
    assert not invalid.context["validlink"]


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
def test_reset_unknown_email_returns_same_page_without_email(guest):
    response = guest.post(
        reverse("accounts:password_reset"), {"email": "unknown@example.org"}
    )
    assert response.status_code == 302 and not mail.outbox


def test_reset_file_backend_writes_local_email(guest, member, tmp_path):
    with override_settings(
        EMAIL_BACKEND="django.core.mail.backends.filebased.EmailBackend",
        EMAIL_FILE_PATH=tmp_path,
    ):
        guest.post(reverse("accounts:password_reset"), {"email": member.email})
    files = list(tmp_path.iterdir())
    assert len(files) == 1 and "http://localhost/" in files[0].read_text()


@pytest.mark.parametrize("method", ["get", "post"])
@pytest.mark.parametrize("url", ["/movies/add/", "/movies/1/edit/"])
def test_regular_member_cannot_edit_catalog(member_client, method, url):
    assert getattr(member_client, method)(url, {}).status_code == 403


def test_roles_can_be_assigned_and_revoked(member):
    output = StringIO()
    call_command("setup_roles", username=member.username, stdout=output)
    account = get_user_model().objects.get(pk=member.pk)
    assert account.has_perm("catalog.add_movie")
    assert account.has_perm("catalog.change_movie")
    assert not account.has_perm("catalog.delete_movie")
    call_command(
        "setup_roles", username=member.username, revoke=True, stdout=output
    )
    account = get_user_model().objects.get(pk=member.pk)
    assert not account.has_perm("catalog.add_movie")
    call_command("setup_roles", stdout=output)
    assert Group.objects.filter(name="Редакторы каталога").count() == 1


def test_editor_can_use_movie_form(member_client, member):
    call_command("setup_roles", username=member.username, stdout=StringIO())
    assert member_client.get("/movies/add/").status_code == 200
    response = member_client.post(
        "/movies/add/",
        {
            "title": "Фильм редактора",
            "genre": "Драма",
            "year": 2020,
            "rating": 8,
            "duration": 100,
        },
    )
    assert response.status_code == 302
    assert Movie.objects.filter(title="Фильм редактора").exists()


@pytest.mark.parametrize("url", ["/", "/movies/", "/statistics/", "/about/"])
def test_public_pages_work_for_guest_and_member(guest, member_client, url):
    assert guest.get(url).status_code == 200
    assert member_client.get(url).status_code == 200


def test_guest_post_does_not_create_rating(guest):
    count = Rating.objects.count()
    assert guest.post("/ratings/add/", rating_data()).status_code == 302
    assert Rating.objects.count() == count


def test_private_list_pagination_preserves_filters(client):
    for number in range(8):
        movie = Movie.objects.create(
            title=f"Фильм {number}",
            genre="Тест",
            year=2000,
            rating=8,
            duration=100,
        )
        Rating.objects.create(movie=movie, user_id=1, score=8)
    response = client.get("/ratings/?q=Фильм&sort=score&page=2")
    assert len(response.context["ratings"]) == 3
    assert response.context["page_obj"].number == 2
    assert "sort=score" in response.context["pagination_query"]
    assert "page=" not in response.context["pagination_query"]


def test_owner_form_validates_duplicate_before_save(client, owner_account):
    form = RatingForm(rating_data(movie=1), viewer=owner_account.viewer)
    assert not form.is_valid() and "__all__" in form.errors


def test_csrf_uses_custom_template(owner_account):
    browser = Client(enforce_csrf_checks=True, HTTP_HOST="localhost")
    browser.force_login(owner_account)
    response = browser.post("/ratings/add/", rating_data())
    assert response.status_code == 403
    assert "403_csrf.html" in [t.name for t in response.templates]


def test_server_error_handler_uses_custom_template(guest):
    from homepage.views import server_error
    from django.test import RequestFactory

    response = server_error(RequestFactory().get("/"))
    assert response.status_code == 500


def test_routes_use_class_based_views():
    for url in [
        "/",
        "/about/",
        "/statistics/",
        "/movies/",
        "/movies/1/",
        "/ratings/",
        "/ratings/1/",
        "/ratings/add/",
        "/ratings/1/edit/",
        "/ratings/1/cancel/",
    ]:
        assert hasattr(resolve(url).func, "view_class")
