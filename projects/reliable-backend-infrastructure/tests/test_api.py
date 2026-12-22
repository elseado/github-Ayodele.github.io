import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from database import Base, get_db
from main import app


@pytest.fixture()
def client():
    # Each test gets a clean in-memory SQLite database. The application can
    # use PostgreSQL through DATABASE_URL outside the test environment.
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def test_home_reports_service_running(client) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"
    assert response.json()["phase"] == "4 - Observability"


def test_health_endpoint_reports_healthy(client) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert "timestamp" in response.json()

def test_readiness_endpoint_reports_database_connected(client) -> None:
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["database"] == "connected"

def test_create_and_retrieve_task(client) -> None:
    create_response = client.post(
        "/api/v1/tasks",
        json={"text": "Simulated voice transcription request"},
    )

    assert create_response.status_code == 201
    created_task = create_response.json()
    assert created_task["status"] == "queued"

    get_response = client.get(f"/api/v1/tasks/{created_task['id']}")

    assert get_response.status_code == 200
    assert get_response.json()["id"] == created_task["id"]
    assert get_response.json()["text"] == "Simulated voice transcription request"


def test_retrieving_unknown_task_returns_404(client) -> None:
    response = client.get("/api/v1/tasks/not-a-real-task")

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_task_text_is_required(client) -> None:
    response = client.post("/api/v1/tasks", json={"text": ""})

    assert response.status_code == 422


def test_task_is_stored_in_database(client) -> None:
    create_response = client.post(
        "/api/v1/tasks",
        json={"text": "Verify database persistence"},
    )
    task_id = create_response.json()["id"]

    # A separate request/session can retrieve the committed database record.
    get_response = client.get(f"/api/v1/tasks/{task_id}")

    assert get_response.status_code == 200
    assert get_response.json()["id"] == task_id

def test_response_includes_request_id(client) -> None:
    response = client.get("/health")

    request_id = response.headers.get("X-Request-ID")

    assert request_id is not None
    assert len(request_id) == 36
    assert response.status_code == 200

def test_readiness_returns_503_when_database_is_unavailable(
    client
) -> None:
    from sqlalchemy.exc import SQLAlchemyError

    from main import get_db

    def failing_get_db():
        class FailingDatabaseSession:
            def execute(self, statement):
                raise SQLAlchemyError("Simulated database failure")

        yield FailingDatabaseSession()

    app.dependency_overrides[get_db] = failing_get_db

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database is unavailable"

def test_health_remains_healthy_when_database_is_unavailable(
    client
    ) -> None:
    from sqlalchemy.exc import SQLAlchemyError

    from main import get_db

    def failing_get_db():
        class FailingDatabaseSession:
            def execute(self, statement):
                raise SQLAlchemyError("Simulated database failure")

        yield FailingDatabaseSession()

    app.dependency_overrides[get_db] = failing_get_db

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"