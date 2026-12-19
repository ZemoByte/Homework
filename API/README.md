# Coursework Task API

A small FastAPI service with SQLite storage for tracking coursework tasks by
week, status, score, and notes.

## Files

| File | Purpose |
|---|---|
| `main.py` | FastAPI app, Pydantic models, SQLite setup, CRUD routes |
| `test_api.py` | Unit tests with FastAPI TestClient |
| `coursework.db` | Local SQLite database created on first run (not committed) |

## Run

```bash
.venv/bin/uvicorn API.main:app --reload
```

Open API docs at `http://localhost:8000/docs`.

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/` | API name and docs link |
| GET | `/health` | Health check |
| GET | `/tasks` | List tasks, optional `status`, `week`, `limit`, `offset` |
| GET | `/tasks/summary` | Total, counts by status, average score |
| GET | `/tasks/{id}` | Get one task |
| POST | `/tasks` | Create a task |
| PATCH | `/tasks/{id}` | Update selected fields |
| DELETE | `/tasks/{id}` | Delete a task |

## Example

```bash
curl -s -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"week": 1, "title": "Practice API", "status": "in_progress", "score": 85}'

curl -s http://localhost:8000/tasks
curl -s http://localhost:8000/tasks/summary
curl -s -X PATCH http://localhost:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "done", "score": 95}'
curl -s -X DELETE http://localhost:8000/tasks/1
```

## Tests

```bash
.venv/bin/python API/test_api.py
```
