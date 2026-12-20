from fastapi.testclient import TestClient

from main import app, tasks

client = TestClient(app)


def setup_function() -> None:
    # Keep each test independent while Phase 1 uses in-memory storage.
    tasks.clear()


def test_home_reports_service_running() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint_reports_healthy() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert "timestamp" in response.json()


def test_create_and_retrieve_task() -> None:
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


def test_retrieving_unknown_task_returns_404() -> None:
    response = client.get("/api/v1/tasks/not-a-real-task")

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_task_text_is_required() -> None:
    response = client.post("/api/v1/tasks", json={"text": ""})

    assert response.status_code == 422
