"""Изолированная ORM-база pytest-django; снимок SQL ПР7 сохранён."""
import pytest
from django.core.management import call_command
from django.test import Client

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
def client(orm_data):
    return Client(HTTP_HOST="localhost")
