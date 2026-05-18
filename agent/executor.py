"""Database executor - connects to SQLite, executes SQL, returns DataFrame."""

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


class Executor:
    """Handles database connection and SQL execution."""

    def __init__(self, db_path: str = "database/enterprise.db") -> None:
        self.db_path: str = db_path
        self._conn: Optional[sqlite3.Connection] = None

    def _get_connection(self) -> sqlite3.Connection:
        """Get or create database connection."""
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
        return self._conn

    def execute(self, sql: str) -> Tuple[Optional[pd.DataFrame], int, str]:
        """
        Execute SQL and return (DataFrame, rowcount, operation_type).

        Returns:
            DataFrame: Query results for SELECT, None for other operations
            rowcount: Number of affected rows
            operation_type: 'query', 'insert', 'update', 'delete'
        """
        sql_upper = sql.strip().upper()
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            if sql_upper.startswith("SELECT"):
                cursor.execute(sql)
                rows = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]
                df = pd.DataFrame(rows, columns=columns) if rows else pd.DataFrame()
                return df, len(rows), "query"
            elif sql_upper.startswith("INSERT"):
                cursor.execute(sql)
                conn.commit()
                return None, cursor.rowcount, "insert"
            elif sql_upper.startswith("UPDATE") or sql_upper.startswith("DELETE"):
                cursor.execute(sql)
                conn.commit()
                return None, cursor.rowcount, "update" if sql_upper.startswith("UPDATE") else "delete"
            else:
                return None, 0, "unknown"
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()

    def close(self) -> None:
        """Close database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None
