"""Настройка Django для HTTP-тестов без базы данных и pytest-django."""

import os

import django
import pytest
from django.test import Client
from django.test.utils import setup_test_environment, teardown_test_environment

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cinematch.settings")
django.setup()


@pytest.fixture(scope="session", autouse=True)
def django_test_environment():
    setup_test_environment()
    yield
    teardown_test_environment()


@pytest.fixture
def client():
    return Client(HTTP_HOST="localhost")
