import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["SECRET_KEY"] = "test-secret-key-with-enough-length"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"
os.environ["UPLOAD_DIR"] = str(Path("./pytest-uploads").resolve())
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["FRONTEND_URL"] = "http://localhost:5173"
os.environ["DISABLE_WORKER"] = "true"
os.environ["INLINE_PROCESSING"] = "true"
os.environ["EMBEDDING_BACKEND"] = "tfidf"
os.environ["CURSOR_ENABLED"] = "false"
os.environ["CURSOR_API_KEY"] = ""

from app.core import rate_limit  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def clear_rate_limits():
    rate_limit.hits.clear()
    yield
    rate_limit.hits.clear()


@pytest.fixture()
def client(tmp_path, monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    monkeypatch.setattr(get_settings(), "upload_dir", str(tmp_path / "uploads"))

    def override_db():
        db = session_factory()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
