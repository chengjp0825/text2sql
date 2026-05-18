"""Unit tests for agent/executor.py."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from agent.executor import Executor


class TestExecutor:
    """Test cases for Executor class."""

    @pytest.fixture
    def executor(self, test_db, sample_employees, sample_salaries) -> Executor:
        """Create an Executor with test data."""
        for emp in sample_employees:
            test_db.execute(
                "INSERT INTO employees (emp_id, name, department, level, hire_date, leave_date) VALUES (?, ?, ?, ?, ?, ?)",
                emp
            )
        for sal in sample_salaries:
            test_db.execute(
                "INSERT INTO salaries (id, emp_id, pay_date, salary) VALUES (?, ?, ?, ?)",
                sal
            )
        test_db.commit()

        exec_instance = Executor(db_path=":memory:")
        exec_instance._conn = test_db
        return exec_instance

    def test_select_query_returns_dataframe(self, executor: Executor) -> None:
        """Test SELECT query returns DataFrame with correct data."""
        df, rowcount, op_type = executor.execute("SELECT * FROM employees")

        assert op_type == "query"
        assert rowcount == 3
        assert len(df) == 3
        assert "name" in df.columns
        assert "department" in df.columns

    def test_select_with_filter(self, executor: Executor) -> None:
        """Test SELECT with WHERE clause."""
        df, rowcount, op_type = executor.execute(
            "SELECT * FROM employees WHERE department = 'A'"
        )

        assert op_type == "query"
        assert rowcount == 2
        assert all(df["department"] == "A")

    def test_insert_returns_rowcount(self, executor: Executor) -> None:
        """Test INSERT returns correct rowcount."""
        sql = "INSERT INTO employees (name, department, level, hire_date) VALUES ('Test', 'C', 'Junior', '2024-01-01')"
        df, rowcount, op_type = executor.execute(sql)

        assert op_type == "insert"
        assert rowcount == 1
        assert df is None

    def test_update_returns_rowcount(self, executor: Executor) -> None:
        """Test UPDATE returns correct rowcount."""
        sql = "UPDATE employees SET level = 'Senior' WHERE department = 'A'"
        df, rowcount, op_type = executor.execute(sql)

        assert op_type == "update"
        assert rowcount == 2
        assert df is None

    def test_delete_returns_rowcount(self, executor: Executor) -> None:
        """Test DELETE returns correct rowcount."""
        sql = "DELETE FROM employees WHERE department = 'B'"
        df, rowcount, op_type = executor.execute(sql)

        assert op_type == "delete"
        assert rowcount == 1
        assert df is None

    def test_select_empty_result(self, executor: Executor) -> None:
        """Test SELECT with no results returns empty DataFrame."""
        df, rowcount, op_type = executor.execute(
            "SELECT * FROM employees WHERE department = 'Z'"
        )

        assert op_type == "query"
        assert rowcount == 0
        assert len(df) == 0

    def test_join_query(self, executor: Executor) -> None:
        """Test JOIN query works correctly."""
        sql = """
            SELECT e.name, s.salary, s.pay_date
            FROM employees e
            JOIN salaries s ON e.emp_id = s.emp_id
            WHERE e.department = 'A'
        """
        df, rowcount, op_type = executor.execute(sql)

        assert op_type == "query"
        assert rowcount == 3
        assert "name" in df.columns
        assert "salary" in df.columns
