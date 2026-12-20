# Reliable Backend Infrastructure

A hands-on backend infrastructure project inspired by the reliability requirements of AI voice applications. The service accepts simulated processing-task requests and exposes operational health information.

> **Project status:** Phase 1 — Python, FastAPI and REST API. This is a learning/portfolio project, not a production service. Phase 1 uses temporary in-memory storage; data is lost when the process restarts. PostgreSQL is planned for Phase 2.

## Roadmap

- [x] Phase 1: Python, FastAPI and REST API
- [ ] Phase 2: PostgreSQL and separated storage
- [ ] Phase 3: Docker containerisation
- [ ] Phase 4: Logging, metrics and health checks
- [ ] Phase 5: Automated testing with GitHub Actions
- [ ] Phase 6: Failure testing, alerting and recovery

## Current architecture

```mermaid
flowchart TD
    Client[Simulated voice client] --> API[FastAPI application]
    API --> Routes[REST endpoints]
    Routes --> Memory[(Temporary in-memory task store)]
    API --> Health[/Health endpoint/]
```

The in-memory store is deliberately temporary. Phase 2 will move persistence into PostgreSQL so application compute and data storage can be managed independently.

## Requirements

- Python 3.11 or newer
- PowerShell on Windows, or a compatible terminal
- Internet access to install Python packages

## Run locally (PowerShell)

From the repository root:

```powershell
cd projects/reliable-backend-infrastructure
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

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

In a second terminal, from this project directory:

```powershell
python -m pytest -v
```

## Troubleshooting

- **`python` is not recognised:** try `py --version` and use `py -m venv .venv` if the Python launcher is installed.
- **Activation is blocked:** use the project environment's interpreter directly: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, then `.\.venv\Scripts\python.exe -m uvicorn main:app --reload`. This avoids changing the machine-wide PowerShell execution policy.
- **Port 8000 is busy:** stop the process using the port or run `python -m uvicorn main:app --reload --port 8001`.
- **Import errors:** confirm the virtual environment is active and install dependencies with `python -m pip install -r requirements.txt`.

## Evidence

Test output, architecture updates and screenshots will be added as each phase is implemented and verified. Do not treat planned phases as completed.

## Learning outcomes

The first phase demonstrates a small REST API, request validation with Pydantic, HTTP status codes, API documentation, a health endpoint and automated endpoint tests. The project will expand in later phases to cover persistent storage, containers, observability, CI and resilience testing.
