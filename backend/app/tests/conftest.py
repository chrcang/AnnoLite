# ruff: noqa: E402
import os
import tempfile
import uuid
import warnings
from pathlib import Path

os.environ["ENV"] = "test"
_db_path = Path(tempfile.gettempdir()) / f"annolite_test_{uuid.uuid4().hex}.db"
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_db_path.as_posix()}")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-jwt-signing-32bytes!")

import pytest
from fastapi.testclient import TestClient

from app.core.security import get_password_hash
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.main import app
from app.models.user import User

from app.tests.helpers import assert_success, login_headers, create_annotator, create_project_with_text, assign_project  # noqa: F401


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    db.add(
        User(
            username="admin",
            password_hash=get_password_hash("Admin123456!"),
            display_name="Admin",
            role="admin",
        )
    )
    db.commit()
    db.close()
    yield


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def _suppress_httpx_app_deprecation():
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message="The 'app' shortcut is now deprecated",
            category=DeprecationWarning,
        )
        yield
