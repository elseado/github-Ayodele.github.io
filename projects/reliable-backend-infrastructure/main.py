import json
import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request, status
from prometheus_client import Counter, Histogram, make_asgi_app
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import TaskRecord


# --------------------------------------------------
# Logging configuration
# --------------------------------------------------


class JSONFormatter(logging.Formatter):
    """Format application logs as structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.fromtimestamp(
                record.created, timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", None),
            "method": getattr(record, "method", None),
            "endpoint": getattr(record, "endpoint", None),
            "status_code": getattr(record, "status_code", None),
            "duration_seconds": getattr(record, "duration_seconds", None),
            "task_id": getattr(record, "task_id", None),
        }

        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_entry)


handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())

logger = logging.getLogger("reliable_backend")
logger.setLevel(logging.INFO)
logger.handlers.clear()
logger.addHandler(handler)
logger.propagate = False


# --------------------------------------------------
# Prometheus metrics
# --------------------------------------------------

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "endpoint", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request processing duration in seconds",
    ["method", "endpoint"],
)


# --------------------------------------------------
# Application startup
# --------------------------------------------------

@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Create the table for this learning project.
    # Production systems should use managed schema migrations.
    Base.metadata.create_all(bind=engine)
    logger.info("Application startup completed")
    yield
    logger.info("Application shutdown completed")


app = FastAPI(
    title="Reliable Backend Infrastructure",
    description=(
        "A learning project demonstrating API design and operational "
        "reliability patterns for a simulated voice-task service."
    ),
    version="0.3.0",
    lifespan=lifespan,
)


# --------------------------------------------------
# HTTP request tracking middleware
# --------------------------------------------------

@app.middleware("http")
async def track_requests(request: Request, call_next):
    request_id = str(uuid4())
    start_time = time.perf_counter()

    status_code = 500


    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response

    except Exception:
        logger.exception(
            "Unhandled request error",
            extra={
                "request_id": request_id,
                "method": request.method,
                "endpoint": request.url.path,
            },
        )
        raise

    finally:
        duration = time.perf_counter() - start_time

        route = request.scope.get("route")
        endpoint = getattr(route, "path", request.url.path)

        HTTP_REQUESTS_TOTAL.labels(
            method=request.method,
            endpoint=endpoint,
            status_code=str(status_code),
        ).inc()

        HTTP_REQUEST_DURATION_SECONDS.labels(
            method=request.method,
            endpoint=endpoint,
        ).observe(duration)

        logger.info(
            "HTTP request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "endpoint": endpoint,
                "status_code": status_code,
                "duration_seconds": round(duration, 4),
            }
        )
# --------------------------------------------------
# Application endpoints
# --------------------------------------------------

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
        "phase": "4 - Observability",
    }


@app.get("/health", tags=["operations"])
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

@app.get("/ready", tags=["operations"])
def readiness_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Verify that the application can communicate with its database."""
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except SQLAlchemyError:
        logger.exception("Database readiness check failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        )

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

    logger.info("Task created", extra={"task_id": task.id})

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


# --------------------------------------------------
# Prometheus metrics endpoint
# --------------------------------------------------

app.mount("/metrics", make_asgi_app())
