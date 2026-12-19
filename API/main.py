from contextlib import contextmanager
from datetime import datetime, timezone
from enum import Enum
import os
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException, Query, Response
from pydantic import BaseModel, Field

DB_PATH = Path(os.environ.get("COURSEWORK_DB", Path(__file__).with_name("coursework.db")))


class Status(str, Enum):
    pending = "pending"
    in_progress = "in_progress"
    done = "done"


class TaskCreate(BaseModel):
    week: int = Field(ge=1, le=20)
    title: str = Field(min_length=1, max_length=120)
    status: Status = Status.pending
    score: float | None = Field(default=None, ge=0, le=100)
    notes: str = Field(default="", max_length=1000)


class TaskUpdate(BaseModel):
    week: int | None = Field(default=None, ge=1, le=20)
    title: str | None = Field(default=None, min_length=1, max_length=120)
    status: Status | None = None
    score: float | None = Field(default=None, ge=0, le=100)
    notes: str | None = Field(default=None, max_length=1000)


class Task(TaskCreate):
    id: int
    created_at: str
    updated_at: str


@contextmanager
def db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db():
    with db() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                week INTEGER NOT NULL CHECK (week BETWEEN 1 AND 20),
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'in_progress', 'done')),
                score REAL CHECK (score IS NULL OR (score >= 0 AND score <= 100)),
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_task(connection, task_id):
    row = connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return Task(**dict(row))


init_db()
app = FastAPI(title="Coursework Task API", version="1.0.0")


@app.get("/")
def root():
    return {"name": "Coursework Task API", "docs": "/docs", "tasks": "/tasks"}


@app.get("/health")
def health():
    with db() as connection:
        connection.execute("SELECT 1").fetchone()
    return {"status": "ok"}


@app.get("/tasks", response_model=list[Task])
def list_tasks(
    status: Status | None = None,
    week: int | None = Query(default=None, ge=1, le=20),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    query = "SELECT * FROM tasks"
    clauses = []
    params = []
    if status is not None:
        clauses.append("status = ?")
        params.append(status.value)
    if week is not None:
        clauses.append("week = ?")
        params.append(week)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY week, id LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    with db() as connection:
        rows = connection.execute(query, params).fetchall()
    return [Task(**dict(row)) for row in rows]


@app.get("/tasks/summary")
def task_summary():
    with db() as connection:
        total = connection.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        average = connection.execute("SELECT AVG(score) FROM tasks").fetchone()[0]
        rows = connection.execute(
            "SELECT status, COUNT(*) AS count FROM tasks GROUP BY status"
        ).fetchall()

    by_status = {status.value: 0 for status in Status}
    for row in rows:
        by_status[row["status"]] = row["count"]
    return {
        "total": total,
        "by_status": by_status,
        "average_score": round(average, 2) if average is not None else None,
    }


@app.get("/tasks/{task_id}", response_model=Task)
def read_task(task_id: int):
    with db() as connection:
        return get_task(connection, task_id)


@app.post("/tasks", response_model=Task, status_code=201)
def create_task(payload: TaskCreate):
    data = payload.model_dump(mode="json")
    now = utc_now()
    with db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO tasks (week, title, status, score, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (data["week"], data["title"], data["status"], data["score"],
             data["notes"], now, now),
        )
        return get_task(connection, cursor.lastrowid)


@app.patch("/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, payload: TaskUpdate):
    changes = payload.model_dump(exclude_unset=True, mode="json")
    with db() as connection:
        get_task(connection, task_id)
        if changes:
            changes["updated_at"] = utc_now()
            assignments = ", ".join(f"{column} = ?" for column in changes)
            values = list(changes.values()) + [task_id]
            connection.execute(f"UPDATE tasks SET {assignments} WHERE id = ?", values)
        return get_task(connection, task_id)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    with db() as connection:
        get_task(connection, task_id)
        connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    return Response(status_code=204)
