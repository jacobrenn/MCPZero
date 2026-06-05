import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterable

from src.core.base_tool import BaseTool
from src.paths import DB_PATH, ensure_runtime_dirs


_WRITE_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|VACUUM|PRAGMA|ATTACH|DETACH)\b",
    re.IGNORECASE,
)


class PostgresTool(BaseTool):
    """
    SQLite-backed database tool that simulates a Postgres-like tool surface.

    Yes, the name says Postgres and the implementation is SQLite. Branding survived;
    infrastructure did not.
    """

    def __init__(self, db_path: str | Path = DB_PATH):
        super().__init__()
        ensure_runtime_dirs()
        self.db_path = str(Path(db_path).resolve())
        self.name = "postgres"
        self.description = "Interface for querying the system database."
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS users "
                "(id INTEGER PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL)"
            )
            conn.execute(
                "INSERT OR IGNORE INTO users (id, name, role) VALUES "
                "(1, 'Admin', 'Superuser'), (2, 'Guest', 'Viewer')"
            )
            conn.commit()

    def execute(self, identity: str, arguments: Dict[str, Any]) -> Any:
        action = arguments.get("action")
        if action == "query_read":
            return self.query_read(identity, **arguments)
        if action == "query_write":
            return self.query_write(identity, **arguments)
        if action == "list_tables":
            return self.list_tables(identity, **arguments)
        raise ValueError(f"Unsupported action: {action}")

    def query_read(self, identity: str, query: str, **_: Any) -> Dict[str, Any]:
        self._validate_query(query)
        if self._looks_like_write(query):
            raise PermissionError("Read-only query rejected because it contains write/admin SQL.")
        return self._run_query(query, write=False)

    def query_write(self, identity: str, query: str, **_: Any) -> Dict[str, Any]:
        self._validate_query(query)
        return self._run_query(query, write=True)

    def list_tables(self, identity: str, **_: Any) -> Dict[str, Any]:
        return self._run_query("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;", write=False)

    def _validate_query(self, query: str) -> None:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("A non-empty SQL query is required.")
        # sqlite3.execute blocks multiple statements, but failing early gives cleaner errors.
        if ";" in query.strip().rstrip(";"):
            raise ValueError("Multiple SQL statements are not allowed.")

    def _looks_like_write(self, query: str) -> bool:
        return bool(_WRITE_KEYWORDS.search(query))

    def _run_query(self, query: str, write: bool = False) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            if write:
                conn.commit()
                return {"status": "success", "changes": cursor.rowcount}

            columns = [d[0] for d in (cursor.description or [])]
            rows: Iterable[tuple[Any, ...]] = cursor.fetchall()
            return {"columns": columns, "rows": list(rows)}

    def get_schema(self) -> Dict[str, Any]:
        return {
            "oneOf": [
                {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Read-only SQL query to execute"}
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
                {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Write SQL query to execute"}
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
                {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
            ]
        }
