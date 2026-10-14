"""Настройка Django для HTTP-тестов без базы данных и pytest-django."""

import os

import django
import pytest
from django.test import Client, override_settings
from django.test.utils import setup_test_environment, teardown_test_environment

from db.database import BASE_DIR
from db.import_json import import_data

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cinematch.settings")
django.setup()


@pytest.fixture(scope="session", autouse=True)
def django_test_environment():
    setup_test_environment()
    yield
    teardown_test_environment()


@pytest.fixture
def sql_database(tmp_path):
    """Каждый HTTP-тест получает отдельный снимок данных ПР3."""
    database_path = tmp_path / "test.sqlite"
    import_data(BASE_DIR / "data", database_path)
    return database_path


@pytest.fixture
def client(sql_database):
    with override_settings(SQL_DATABASE_PATH=sql_database):
        yield Client(HTTP_HOST="localhost")
