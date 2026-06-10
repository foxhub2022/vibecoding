import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


@asynccontextmanager
async def lifespan(_: FastAPI):
    with connect():
        pass
    yield


app = FastAPI(title="Team Todo Demo API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class UserCreate(BaseModel):
    username: str


class TeamCreate(BaseModel):
    name: str


class TeamMemberCreate(BaseModel):
    user_id: int


class TodoCreate(BaseModel):
    title: str


class TodoUpdate(BaseModel):
    title: Optional[str] = None
    done: Optional[bool] = None


def database_path() -> Path:
    # 测试通过环境变量覆盖路径，确保每个用例使用独立 SQLite 数据库。 / Tests override this path so each case gets an isolated SQLite database.
    configured = os.environ.get("TODO_DB_PATH")
    if configured:
        return Path(configured)
    return Path(__file__).with_name("todos.db")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect() -> sqlite3.Connection:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    # SQLite 需要每个连接显式开启外键约束。 / SQLite requires enabling foreign keys on each connection.
    connection.execute("PRAGMA foreign_keys = ON")
    ensure_schema(connection)
    return connection


def ensure_schema(connection: sqlite3.Connection) -> None:
    # 表结构对应 code/spec/todo_api_spec.md，启动时重复执行也安全。 / The schema mirrors code/spec/todo_api_spec.md and is safe to run on startup.
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS team_members (
            team_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            joined_at TEXT NOT NULL,
            PRIMARY KEY (team_id, user_id),
            FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE
        );
        """
    )
    connection.commit()


def validate_text(value: str, field_name: str, max_length: int) -> str:
    # Spec 要求存储去除首尾空白后的值，而不是只校验原始输入。 / The spec requires storing trimmed values, not just validating raw input.
    if not isinstance(value, str):
        raise HTTPException(status_code=422, detail=f"{field_name} must be a string")
    stripped = value.strip()
    if not stripped or len(stripped) > max_length:
        raise HTTPException(status_code=422, detail=f"{field_name} must be 1-{max_length} characters")
    return stripped


def row_to_user(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "username": row["username"], "created_at": row["created_at"]}


def row_to_team(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "name": row["name"], "created_at": row["created_at"]}


def row_to_member(row: sqlite3.Row) -> dict:
    return {
        "team_id": row["team_id"],
        "user_id": row["user_id"],
        "username": row["username"],
        "joined_at": row["joined_at"],
    }


def row_to_todo(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "team_id": row["team_id"],
        "title": row["title"],
        "done": bool(row["done"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def require_team(connection: sqlite3.Connection, team_id: int) -> sqlite3.Row:
    team = connection.execute("SELECT * FROM teams WHERE id = ?", (team_id,)).fetchone()
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")
    return team


def require_user(connection: sqlite3.Connection, user_id: int) -> sqlite3.Row:
    user = connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def get_team_todo(connection: sqlite3.Connection, team_id: int, todo_id: int) -> sqlite3.Row:
    # 团队范围查询防止通过其他团队读取或修改待办。 / Team-scoped lookup prevents reading or changing a todo through another team.
    todo = connection.execute(
        "SELECT * FROM todos WHERE id = ? AND team_id = ?",
        (todo_id, team_id),
    ).fetchone()
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@app.post("/users", status_code=201)
def create_user(payload: UserCreate):
    username = validate_text(payload.username, "username", 30)
    now = utc_now()
    try:
        with connect() as connection:
            cursor = connection.execute(
                "INSERT INTO users (username, created_at) VALUES (?, ?)",
                (username, now),
            )
            user = connection.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return row_to_user(user)
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Username already exists")


@app.get("/users")
def list_users():
    with connect() as connection:
        rows = connection.execute("SELECT * FROM users ORDER BY id ASC").fetchall()
        return [row_to_user(row) for row in rows]


@app.post("/teams", status_code=201)
def create_team(payload: TeamCreate):
    name = validate_text(payload.name, "name", 50)
    now = utc_now()
    try:
        with connect() as connection:
            cursor = connection.execute(
                "INSERT INTO teams (name, created_at) VALUES (?, ?)",
                (name, now),
            )
            team = connection.execute("SELECT * FROM teams WHERE id = ?", (cursor.lastrowid,)).fetchone()
            return row_to_team(team)
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Team name already exists")


@app.get("/teams")
def list_teams():
    with connect() as connection:
        rows = connection.execute("SELECT * FROM teams ORDER BY id ASC").fetchall()
        return [row_to_team(row) for row in rows]


@app.get("/teams/{team_id}/members")
def list_team_members(team_id: int):
    with connect() as connection:
        require_team(connection, team_id)
        rows = connection.execute(
            """
            SELECT tm.team_id, tm.user_id, u.username, tm.joined_at
            FROM team_members tm
            JOIN users u ON u.id = tm.user_id
            WHERE tm.team_id = ?
            ORDER BY tm.user_id ASC
            """,
            (team_id,),
        ).fetchall()
        return [row_to_member(row) for row in rows]


@app.post("/teams/{team_id}/members")
def add_team_member(team_id: int, payload: TeamMemberCreate):
    now = utc_now()
    with connect() as connection:
        require_team(connection, team_id)
        user = require_user(connection, payload.user_id)
        existing = connection.execute(
            "SELECT * FROM team_members WHERE team_id = ? AND user_id = ?",
            (team_id, payload.user_id),
        ).fetchone()
        # Spec 规定重复添加同一成员是幂等操作。 / The spec defines adding the same member twice as idempotent.
        if existing is None:
            connection.execute(
                "INSERT INTO team_members (team_id, user_id, joined_at) VALUES (?, ?, ?)",
                (team_id, payload.user_id, now),
            )
        member = connection.execute(
            """
            SELECT tm.team_id, tm.user_id, u.username, tm.joined_at
            FROM team_members tm
            JOIN users u ON u.id = tm.user_id
            WHERE tm.team_id = ? AND tm.user_id = ?
            """,
            (team_id, user["id"]),
        ).fetchone()
        return row_to_member(member)


@app.delete("/teams/{team_id}/members/{user_id}", status_code=204)
def remove_team_member(team_id: int, user_id: int):
    with connect() as connection:
        require_team(connection, team_id)
        require_user(connection, user_id)
        existing = connection.execute(
            "SELECT * FROM team_members WHERE team_id = ? AND user_id = ?",
            (team_id, user_id),
        ).fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="Team member not found")
        connection.execute(
            "DELETE FROM team_members WHERE team_id = ? AND user_id = ?",
            (team_id, user_id),
        )
        return Response(status_code=204)


@app.post("/teams/{team_id}/todos", status_code=201)
def create_team_todo(team_id: int, payload: TodoCreate):
    title = validate_text(payload.title, "title", 100)
    now = utc_now()
    with connect() as connection:
        require_team(connection, team_id)
        cursor = connection.execute(
            """
            INSERT INTO todos (team_id, title, done, created_at, updated_at)
            VALUES (?, ?, 0, ?, ?)
            """,
            (team_id, title, now, now),
        )
        todo = connection.execute("SELECT * FROM todos WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return row_to_todo(todo)


@app.get("/teams/{team_id}/todos")
def list_team_todos(team_id: int, status: str = Query(default="all")):
    if status not in {"all", "active", "done"}:
        raise HTTPException(status_code=422, detail="status must be all, active, or done")
    with connect() as connection:
        require_team(connection, team_id)
        sql = "SELECT * FROM todos WHERE team_id = ?"
        params: list[int] = [team_id]
        # 在 SQL 中同时保留团队隔离和状态筛选，避免应用层误混团队数据。 / Keep team isolation and status filtering in SQL to avoid mixing team data in application code.
        if status == "active":
            sql += " AND done = ?"
            params.append(0)
        elif status == "done":
            sql += " AND done = ?"
            params.append(1)
        sql += " ORDER BY id ASC"
        rows = connection.execute(sql, params).fetchall()
        return [row_to_todo(row) for row in rows]


@app.patch("/teams/{team_id}/todos/{todo_id}")
def update_team_todo(team_id: int, todo_id: int, payload: TodoUpdate):
    if payload.title is None and payload.done is None:
        raise HTTPException(status_code=422, detail="title or done is required")

    with connect() as connection:
        require_team(connection, team_id)
        get_team_todo(connection, team_id, todo_id)

        updates = []
        params = []
        # 只生成请求中出现的字段，保持 PATCH 的部分更新语义。 / Build only requested assignments so PATCH remains a partial update.
        if payload.title is not None:
            updates.append("title = ?")
            params.append(validate_text(payload.title, "title", 100))
        if payload.done is not None:
            updates.append("done = ?")
            params.append(1 if payload.done else 0)
        updates.append("updated_at = ?")
        params.append(utc_now())
        params.extend([todo_id, team_id])

        connection.execute(
            f"UPDATE todos SET {', '.join(updates)} WHERE id = ? AND team_id = ?",
            params,
        )
        todo = get_team_todo(connection, team_id, todo_id)
        return row_to_todo(todo)


@app.delete("/teams/{team_id}/todos/{todo_id}", status_code=204)
def delete_team_todo(team_id: int, todo_id: int):
    with connect() as connection:
        require_team(connection, team_id)
        get_team_todo(connection, team_id, todo_id)
        connection.execute(
            "DELETE FROM todos WHERE id = ? AND team_id = ?",
            (todo_id, team_id),
        )
        return Response(status_code=204)
