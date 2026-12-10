"""Database connection, initialization, and transaction helpers for Big Brew."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Sequence

from flask import Flask, current_app, g

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = Path(os.environ.get("BIGBREW_DB_PATH", str(BASE_DIR / "bigbrew.db")))
SCHEMA_PATH = BASE_DIR / "schema.sql"
SEED_PATH = BASE_DIR / "seed.sql"


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    """Resolve the SQLite database file path from argument, Flask config, or default."""
    if db_path is not None:
        return Path(db_path)
    try:
        configured = current_app.config.get("DATABASE")
        if configured:
            return Path(configured)
    except RuntimeError:
        pass
    return DEFAULT_DB_PATH


def connect_db(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with Row factory and foreign-key enforcement enabled."""
    target = resolve_db_path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


def get_db() -> sqlite3.Connection:
    """Get or create the per-request SQLite connection stored on Flask `g`."""
    if "db" not in g:
        g.db = connect_db()
    return g.db


def close_db(_exception: BaseException | None = None) -> None:
    """Close the per-request SQLite connection if present."""
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Execute a block inside an explicit SQLite transaction with rollback on error."""
    started_here = not conn.in_transaction
    if started_here:
        conn.execute("BEGIN IMMEDIATE;")
    try:
        yield conn
        if started_here:
            conn.commit()
    except Exception:
        if started_here and conn.in_transaction:
            conn.rollback()
        raise


def fetch_all(
    conn: sqlite3.Connection, sql: str, params: Sequence[Any] = ()
) -> list[sqlite3.Row]:
    """Run a parameterized SELECT query and return all matching rows."""
    return conn.execute(sql, tuple(params)).fetchall()


def fetch_one(
    conn: sqlite3.Connection, sql: str, params: Sequence[Any] = ()
) -> sqlite3.Row | None:
    """Run a parameterized SELECT query and return the first row or None."""
    return conn.execute(sql, tuple(params)).fetchone()


def execute_write(
    conn: sqlite3.Connection, sql: str, params: Sequence[Any] = ()
) -> sqlite3.Cursor:
    """Execute a parameterized INSERT, UPDATE, or DELETE statement."""
    return conn.execute(sql, tuple(params))


def init_db(
    db_path: str | Path | None = None,
    *,
    seed: bool = True,
    reset: bool = False,
) -> Path:
    """Create database tables from schema.sql and optionally load seed.sql."""
    target = resolve_db_path(db_path)
    if reset and target.exists():
        target.unlink()

    conn = connect_db(target)
    try:
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        if seed and SEED_PATH.exists():
            seed_sql = SEED_PATH.read_text(encoding="utf-8")
            conn.executescript(seed_sql)
        conn.commit()
    finally:
        conn.close()
    return target


def ensure_db_initialized(db_path: str | Path | None = None) -> Path:
    """Initialize and seed the database only if the file or core tables do not exist."""
    target = resolve_db_path(db_path)
    if not target.exists():
        return init_db(target, seed=True, reset=False)

    conn = connect_db(target)
    try:
        row = fetch_one(
            conn,
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'users';",
        )
    finally:
        conn.close()

    if row is None:
        return init_db(target, seed=True, reset=False)
    return target


def init_app(app: Flask) -> None:
    """Register database teardown and CLI initialization command on the Flask app."""
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command() -> None:
        """Initialize the Big Brew SQLite database with schema and fictional seed data."""
        path = init_db(seed=True, reset=True)
        print(f"Initialized Big Brew database at: {path}")


if __name__ == "__main__":
    initialized_path = init_db(seed=True, reset=True)
    print(f"Big Brew database initialized and seeded at: {initialized_path}")
