"""Настройка Django для HTTP-тестов без базы данных и pytest-django."""

import os

import django
import pytest
from django.test import Client

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cinematch.settings")
django.setup()


@pytest.fixture
def client():
    return Client(HTTP_HOST="localhost")
