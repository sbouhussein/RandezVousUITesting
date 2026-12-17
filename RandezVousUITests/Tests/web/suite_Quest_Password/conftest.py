import pytest


@pytest.fixture(autouse=True)
def password_quest_backend(fresh_web_backend):
    """Each test puts a join password on a shared quest (join_password), so the backend restarts around it to drop its
    quest cache. Grants, which would skip every join check, are cleared by each test's cleanup marker."""
    yield
