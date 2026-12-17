import pytest


@pytest.fixture(autouse=True)
def account_required_backend(fresh_web_backend):
    """Each test edits a shared quest's access settings, so the backend restarts around it to drop its quest cache."""
    yield
