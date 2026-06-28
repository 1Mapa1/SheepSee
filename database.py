import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "history.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                processed_at TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                result_filename TEXT NOT NULL,
                sheep_count INTEGER NOT NULL,
                processing_time_seconds REAL NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def add_record(original_filename, result_filename, sheep_count, processing_time_seconds):
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO history (
                processed_at,
                original_filename,
                result_filename,
                sheep_count,
                processing_time_seconds
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                original_filename,
                result_filename,
                sheep_count,
                processing_time_seconds,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_recent_history(limit=20):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                id,
                processed_at,
                original_filename,
                result_filename,
                sheep_count,
                processing_time_seconds
            FROM history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
