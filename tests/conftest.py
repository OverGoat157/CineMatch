"""Изолированная ORM-база pytest-django; снимок SQL ПР7 сохранён."""

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

from django.test import Client

from catalog.models import Viewer

from db.database import BASE_DIR
from db.import_json import import_data


@pytest.fixture
def sql_database(tmp_path):
    database_path = tmp_path / "test.sqlite"
    import_data(BASE_DIR / "data", database_path)
    return database_path


@pytest.fixture
def orm_data(db):
    call_command("import_pr7", verbosity=0)


@pytest.fixture
def owner_account(orm_data):
    account = get_user_model().objects.create_superuser(
        "project_owner", email="owner@example.org", password="OwnerPass!9382"
    )
    viewer = Viewer.objects.get(pk=1)
    viewer.account = account
    viewer.save(update_fields=["account"])
    return account


@pytest.fixture
def client(owner_account):
    """Автор прежних оценок и редактор каталога для регрессионных тестов."""
    browser = Client(HTTP_HOST="localhost")
    browser.force_login(owner_account)
    return browser


@pytest.fixture
def guest(orm_data):
    return Client(HTTP_HOST="localhost")


@pytest.fixture
def member(orm_data):
    return get_user_model().objects.create_user(
        "member",
        email="member@example.org",
        password="MemberPass!9382",
        first_name="Новый зритель",
    )


@pytest.fixture
def member_client(member):
    browser = Client(HTTP_HOST="localhost")
    browser.force_login(member)
    return browser
