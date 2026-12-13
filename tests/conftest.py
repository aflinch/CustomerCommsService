import os
import tempfile

import pytest

# Configure the environment *before* importing the application modules.
_db_fd, _db_path = tempfile.mkstemp(suffix=".db", prefix="comms-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_path}"
os.environ["API_KEY"] = "test-key"
os.environ["ENABLE_SCHEDULER"] = "false"
os.environ["PROVIDER_MODE"] = "console"

from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers():
    return {"X-API-Key": "test-key"}


@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def template_payload():
    return {
        "name": "welcome",
        "channel": "email",
        "subject": "Welcome",
        "body": "Hi {{name}}!",
    }
