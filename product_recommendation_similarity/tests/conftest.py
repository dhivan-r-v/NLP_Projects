import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:  # runs startup, so the real model is loaded
        yield test_client
