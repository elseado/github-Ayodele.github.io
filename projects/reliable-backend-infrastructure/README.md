# Reliable Backend Infrastructure

A hands-on backend infrastructure project inspired by the reliability requirements of AI voice applications. The service accepts simulated processing-task requests and exposes operational health information.

> **Project status:** Phase 2 implementation — SQLAlchemy persistence with PostgreSQL support. Automated endpoint tests use an isolated in-memory SQLite database. PostgreSQL runtime verification is a separate validation step; do not treat it as complete until tested against a running PostgreSQL instance.

## Roadmap

- [x] Phase 1: Python, FastAPI and REST API
- [x] Phase 2 implementation: SQLAlchemy database layer and persistent task records
- [ ] Phase 2 validation: Run the service against PostgreSQL and verify persistence across restarts
- [ ] Phase 3: Docker containerisation
- [ ] Phase 4: Logging, metrics and health checks
- [ ] Phase 5: Automated testing with GitHub Actions
- [ ] Phase 6: Failure testing, alerting and recovery

## Architecture

```mermaid
flowchart TD
    Client[Simulated voice client] --> API[FastAPI application]
    API --> Validation[Request validation]
    Validation --> ORM[SQLAlchemy database layer]
    ORM --> DB[(PostgreSQL)]
    API --> Health[/Health endpoint/]
    Tests[Pytest] --> TestDB[(Isolated in-memory SQLite)]
```

The API and database are separate components. FastAPI handles HTTP requests, SQLAlchemy maps Python objects to database records, and PostgreSQL provides persistent storage. SQLite is the default local fallback so the API and automated tests can run before PostgreSQL is available.

## Requirements

- Python 3.11 or newer
- PowerShell on Windows, or a compatible terminal
- PostgreSQL 15 or newer for PostgreSQL runtime validation (or Docker in the next phase)

## Run locally (PowerShell)

From the repository root:

```powershell
cd projects/reliable-backend-infrastructure
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

By default, the application uses a local SQLite file named `tasks.db`. To use PostgreSQL, set the connection string before starting the API. Replace the example password with your own local database password:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://app_user:change_me@localhost:5432/reliable_tasks"
python -m uvicorn main:app --reload
```

The PostgreSQL database and user must exist before starting the service. Keep real credentials out of source control.

Open the interactive API documentation at http://127.0.0.1:8000/docs.

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/` | Service information |
| GET | `/health` | Basic application health response |
| POST | `/api/v1/tasks` | Create a simulated task |
| GET | `/api/v1/tasks/{task_id}` | Retrieve a task |

Example request:

```json
{
  "text": "Simulated voice transcription request"
}
```

## Run tests

In the project directory with the virtual environment active:

```powershell
python -m pytest -v
```

Tests use an isolated in-memory SQLite database and do not require a running PostgreSQL server. They verify request validation, HTTP responses, task creation and retrieval through separate database sessions.

## Troubleshooting

- **`python` is not recognised:** try `py --version` and use `py -m venv .venv` if the Python launcher is installed.
- **Activation is blocked:** use the project environment's interpreter directly: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
- **Port 8000 is busy:** run `python -m uvicorn main:app --reload --port 8001`.
- **Database connection fails:** confirm PostgreSQL is running, the database and user exist, and `DATABASE_URL` contains the correct host, port, database and credentials.
- **Import errors:** confirm the virtual environment is active and run `python -m pip install -r requirements.txt`.

## Evidence

Record the actual test output and PostgreSQL persistence verification here after running them locally. Planned or unverified checks must not be described as completed.

## Learning outcomes

This phase introduces SQLAlchemy 2.x, ORM models, request-scoped database sessions, environment-based database configuration, transaction commits and isolated database tests. The project will next add containerisation, observability, CI and resilience testing.


## Phase 3: Docker Containerisation

The application and PostgreSQL database are containerised and
managed using Docker Compose.

### Implementation

- Created a Dockerfile using Python 3.13 slim.
- Added a .dockerignore file to exclude unnecessary files
  and local secrets from the Docker build context.
- Configured Docker Compose to manage FastAPI and PostgreSQL.
- Configured internal container networking.
- Added PostgreSQL and API health checks.
- Configured environment-based database credentials.
- Added a named Docker volume for persistent PostgreSQL storage.
- Configured automatic container restart policies.

### Deployment

Create a local `.env` file:

```env
POSTGRES_USER=appuser
POSTGRES_PASSWORD=your_local_password
POSTGRES_DB=reliable_backend
```

Build and start:

```powershell
docker compose build
docker compose up -d
docker compose ps
```

### Verification and Testing

The following tests were completed successfully:

1. Docker image built successfully.
2. FastAPI container started and reported healthy.
3. PostgreSQL container started and reported healthy.
4. Created a task through the containerised API.
5. Retrieved the task from PostgreSQL.
6. Restarted the API container and verified data persistence.
7. Restarted the complete Docker Compose environment and
   verified the same task remained available.
8. Inspected API and PostgreSQL logs with no visible
   startup or database connection errors.

### Data Persistence

PostgreSQL data is stored in a named Docker volume:

`postgres_data`

This keeps database storage independent of the lifecycle
of the API and PostgreSQL containers.

To stop the environment without deleting database data:

```powershell
docker compose down
```

To restart:

```powershell
docker compose up -d
```

**Note:** The local `.env` file must not be committed to GitHub.

## Phase 4: Observability and Operational Health

Phase 4 introduces application observability features to make the API easier to monitor, troubleshoot, and operate.

### Implemented features

**1. Structured JSON logging**
- Application logs are formatted as JSON.
- Log entries include timestamps, severity levels, logger names, and messages.
- HTTP request logs include request IDs, HTTP methods, endpoint names, response status codes, and request duration.
- Task creation logs include task IDs.
- Exceptions include traceback information.

**2. Request ID tracking**
- Each HTTP request receives a unique request ID.
- The request ID is included in application logs.
- The API returns the ID in the `X-Request-ID` response header.
- This makes it easier to correlate individual requests during troubleshooting.

**3. Prometheus metrics**
- Exposes application metrics through `/metrics/`.
- Tracks total HTTP requests using `http_requests_total`.
- Measures request processing duration using `http_request_duration_seconds`.
- Records request methods, endpoint templates, and HTTP response status codes.
- Uses normalised route templates such as `/api/v1/tasks/{task_id}` to avoid creating separate metric series for individual task IDs.
- Includes standard Python and process metrics.

**4. Health and readiness checks**

| Endpoint | Purpose |
|---|---|
| `/health` | Confirms that the application is responding. |
| `/ready` | Executes a database query to verify database connectivity. |
| `/metrics/` | Exposes Prometheus metrics. |

The `/ready` endpoint returns HTTP 200 when the database is accessible and HTTP 503 when a database-related error prevents the readiness check.

**5. Docker health monitoring**
- Docker Compose uses `/ready` as the API container health check.
- PostgreSQL has its own `pg_isready` health check.
- The API service waits for PostgreSQL to become healthy before starting.

### Phase 4 validation

The following checks were completed successfully:

- All 7 automated API tests passed.
- Structured JSON application logs were verified.
- HTTP request IDs and response headers were verified.
- Prometheus request counters and duration histograms were inspected.
- Endpoint normalisation was verified.
- `/health` and `/ready` returned successful responses.
- Docker API and PostgreSQL containers reported healthy.
- Docker health-check history showed successful executions with zero consecutive failures.

### Validation commands

```powershell
python -m pytest -v
docker compose up -d --build
docker compose ps
docker compose logs api --tail 20
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/ready
Invoke-WebRequest -UseBasicParsing http://localhost:8000/metrics/
```

### Current observability scope

The application exposes Prometheus-compatible metrics and structured logs. A separate Prometheus server, Grafana dashboards, centralised log aggregation, and production alerting rules have not yet been implemented.

---