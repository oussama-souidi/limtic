import pytest
from cryptography.fernet import Fernet
from rest_framework.test import APIClient


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    from django.core.cache import cache

    cache.clear()


@pytest.fixture(autouse=True)
def _fake_embedder(settings):
    """Deterministic bag-of-words vectors: tests never download a model."""
    settings.EMBEDDING_MODEL = "hash"
    settings.SEARCH_DEFAULT_MODE = "lexical"  # lexical tests stay exact; NLP tests pass `mode`
    settings.SEARCH_SEMANTIC_MIN_SIM = 0.2
    settings.AXE_SUGGESTION_MIN_SIM = 0.0


@pytest.fixture(autouse=True)
def _cin_key(settings):
    settings.CIN_ENCRYPTION_KEY = Fernet.generate_key().decode()


@pytest.fixture
def api():
    return APIClient(enforce_csrf_checks=True)
