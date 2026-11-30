import pytest
from cryptography.fernet import Fernet
from rest_framework.test import APIClient


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    from django.core.cache import cache

    cache.clear()


@pytest.fixture(autouse=True)
def _cin_key(settings):
    settings.CIN_ENCRYPTION_KEY = Fernet.generate_key().decode()


@pytest.fixture
def api():
    return APIClient(enforce_csrf_checks=True)
