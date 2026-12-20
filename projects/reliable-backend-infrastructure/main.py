from contextlib import asynccontextmanager
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import TaskRecord


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Create the table for this learning project. Production systems should
    # use managed schema migrations rather than create_all.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Reliable Backend Infrastructure",
    description=(
        "A learning project demonstrating API design and operational "
        "reliability patterns for a simulated voice-task service."
    ),
    version="0.2.0",
    lifespan=lifespan,
)


class TaskCreate(BaseModel):
    """Validated payload for creating a simulated processing task."""

    text: str = Field(min_length=1, max_length=5000)


class TaskResponse(BaseModel):
    """Task response returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    text: str
    status: str
    created_at: datetime


@app.get("/", tags=["service"])
def home() -> dict[str, str]:
    return {
        "service": "Reliable Backend Infrastructure",
        "status": "running",
        "phase": "2 - Persistent database storage",
    }


@app.get("/health", tags=["operations"])
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post(
    "/api/v1/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)) -> TaskRecord:
    task = TaskRecord(
        id=str(uuid4()),
        text=payload.text,
        status="queued",
        created_at=datetime.now(timezone.utc),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@app.get("/api/v1/tasks/{task_id}", response_model=TaskResponse, tags=["tasks"])
def get_task(task_id: str, db: Session = Depends(get_db)) -> TaskRecord:
    statement = select(TaskRecord).where(TaskRecord.id == task_id)
    task = db.scalar(statement)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return task
