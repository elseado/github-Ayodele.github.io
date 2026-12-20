from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(
    title="Reliable Backend Infrastructure",
    description=(
        "A learning project demonstrating API design and operational "
        "reliability patterns for a simulated voice-task service."
    ),
    version="0.1.0",
)


class TaskCreate(BaseModel):
    """Validated payload for creating a simulated processing task."""

    text: str = Field(min_length=1, max_length=5000)


class Task(TaskCreate):
    """Task response returned by the API."""

    id: str
    status: str
    created_at: datetime


# Temporary Phase 1 storage. Phase 2 will replace this with PostgreSQL.
tasks: dict[str, Task] = {}


@app.get("/", tags=["service"])
def home() -> dict[str, str]:
    return {
        "service": "Reliable Backend Infrastructure",
        "status": "running",
        "phase": "1 - FastAPI and REST API",
    }


@app.get("/health", tags=["operations"])
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post(
    "/api/v1/tasks",
    response_model=Task,
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
)
def create_task(payload: TaskCreate) -> Task:
    task = Task(
        id=str(uuid4()),
        text=payload.text,
        status="queued",
        created_at=datetime.now(timezone.utc),
    )
    tasks[task.id] = task
    return task


@app.get("/api/v1/tasks/{task_id}", response_model=Task, tags=["tasks"])
def get_task(task_id: str) -> Task:
    task = tasks.get(task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return task
