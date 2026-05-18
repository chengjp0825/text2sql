"""Shared test fixtures for the test suite."""

import sqlite3
from typing import Any, Dict, List
from unittest.mock import MagicMock

import pytest


@pytest.fixture
def test_db() -> sqlite3.Connection:
    """Create an in-memory SQLite database for testing."""
    conn = sqlite3.connect(":memory:")
    conn.execute("""
        CREATE TABLE employees (
            emp_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(50) NOT NULL,
            department VARCHAR(50) NOT NULL,
            level VARCHAR(20),
            hire_date DATE NOT NULL,
            leave_date DATE DEFAULT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE salaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            emp_id INTEGER NOT NULL,
            pay_date DATE NOT NULL,
            salary DECIMAL(10, 2) NOT NULL,
            FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
        )
    """)
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture
def sample_employees() -> List[tuple]:
    """Sample employee data for testing."""
    return [
        (1, "张三", "A", "Senior", "2020-03-15", None),
        (2, "李四", "A", "Junior", "2022-07-01", None),
        (3, "王五", "B", "Mid", "2021-11-20", None),
    ]


@pytest.fixture
def sample_salaries() -> List[tuple]:
    """Sample salary data for testing."""
    return [
        (1, 1, "2026-01-01", 8000.00),
        (2, 1, "2026-02-01", 8500.00),
        (3, 2, "2026-01-01", 6000.00),
    ]


@pytest.fixture
def mock_maker_response() -> Dict[str, Any]:
    """Mock successful Maker API response."""
    return {
        "choices": [
            {"message": {"content": "SELECT * FROM employees WHERE department = 'A'"}}
        ]
    }


@pytest.fixture
def mock_reviewer_response() -> Dict[str, Any]:
    """Mock successful Reviewer API response."""
    return {
        "choices": [
            {"message": {"content": "SELECT * FROM employees WHERE department = 'A'"}}
        ]
    }
