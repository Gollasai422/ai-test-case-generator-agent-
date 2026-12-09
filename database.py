
import json
import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "test_cases.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    """Create database tables if they do not already exist."""
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS requirement_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                requirement TEXT NOT NULL,
                feature_summary TEXT DEFAULT '',
                assumptions TEXT DEFAULT '[]',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS test_cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL,
                case_id TEXT NOT NULL,
                scenario_type TEXT NOT NULL,
                title TEXT NOT NULL,
                preconditions TEXT NOT NULL,
                steps TEXT NOT NULL,
                test_data TEXT NOT NULL,
                expected_result TEXT NOT NULL,
                priority TEXT NOT NULL,
                FOREIGN KEY (run_id)
                    REFERENCES requirement_runs(id)
                    ON DELETE CASCADE
            )
        """)


def save_test_cases(requirement, feature_summary, assumptions, cases):
    """Save one requirement and its complete set of test cases."""
    if not requirement or not requirement.strip():
        raise ValueError("Requirement cannot be empty.")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO requirement_runs
                (requirement, feature_summary, assumptions)
            VALUES (?, ?, ?)
            """,
            (
                requirement.strip(),
                feature_summary,
                json.dumps(assumptions, ensure_ascii=False),
            ),
        )

        run_id = cursor.lastrowid

        for case in cases:
            connection.execute(
                """
                INSERT INTO test_cases (
                    run_id, case_id, scenario_type, title,
                    preconditions, steps, test_data,
                    expected_result, priority
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    str(case["case_id"]),
                    case["scenario_type"],
                    case["title"],
                    case["preconditions"],
                    json.dumps(case["steps"], ensure_ascii=False),
                    case["test_data"],
                    case["expected_result"],
                    case["priority"],
                ),
            )

    return run_id


def get_history():
    """Return saved requirements, newest first."""
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT id, requirement, feature_summary, created_at
            FROM requirement_runs
            ORDER BY id DESC
        """).fetchall()

    return [dict(row) for row in rows]


def get_saved_run(run_id):
    """Load a previously saved requirement and its test cases."""
    with get_connection() as connection:
        run = connection.execute(
            """
            SELECT id, requirement, feature_summary, assumptions, created_at
            FROM requirement_runs
            WHERE id = ?
            """,
            (run_id,),
        ).fetchone()

        if run is None:
            return None

        rows = connection.execute(
            """
            SELECT case_id, scenario_type, title, preconditions,
                   steps, test_data, expected_result, priority
            FROM test_cases
            WHERE run_id = ?
            ORDER BY id
            """,
            (run_id,),
        ).fetchall()

    result = dict(run)
    result["assumptions"] = json.loads(result["assumptions"] or "[]")
    result["test_cases"] = []

    for row in rows:
        case = dict(row)
        case["steps"] = json.loads(case["steps"])
        result["test_cases"].append(case)

    return result
