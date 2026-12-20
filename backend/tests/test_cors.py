"""N4: the frontend may call the API with GET and POST only."""

import pytest
from fastapi.testclient import TestClient

from app.main import app, settings

client = TestClient(app)


def preflight(method: str):
    """The question a browser asks before calling the API from the frontend's address."""
    return client.options(
        "/api/analyse",
        headers={"Origin": settings.cors_origins[0], "Access-Control-Request-Method": method},
    )


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_get_and_post_are_allowed(method):
    response = preflight(method)

    assert response.status_code == 200
    allowed = {name.strip() for name in response.headers["access-control-allow-methods"].split(",")}
    assert allowed == {"GET", "POST"}


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_other_methods_are_refused(method):
    assert preflight(method).status_code == 400
