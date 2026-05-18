"""Database initialization script - creates tables and mock data."""

import sqlite3
from pathlib import Path


def init_db(db_path: str = "database/enterprise.db") -> None:
    """Initialize database with tables and sample data."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            emp_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(50) NOT NULL,
            department VARCHAR(50) NOT NULL,
            level VARCHAR(20),
            hire_date DATE NOT NULL,
            leave_date DATE DEFAULT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS salaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            emp_id INTEGER NOT NULL,
            pay_date DATE NOT NULL,
            salary DECIMAL(10, 2) NOT NULL,
            FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM employees")
    if cursor.fetchone()[0] == 0:
        employees = [
            ("张三", "A", "Senior", "2020-03-15", None),
            ("李四", "A", "Junior", "2022-07-01", None),
            ("王五", "B", "Mid", "2021-11-20", None),
            ("赵六", "B", "Senior", "2019-06-10", None),
            ("钱七", "C", "Junior", "2023-01-15", None),
            ("孙八", "C", "Mid", "2020-09-05", None),
            ("周九", "A", "Junior", "2023-03-20", None),
            ("吴十", "B", "Senior", "2018-12-01", None),
        ]
        cursor.executemany(
            "INSERT INTO employees (name, department, level, hire_date, leave_date) VALUES (?, ?, ?, ?, ?)",
            employees
        )

        cursor.execute("SELECT emp_id FROM employees")
        emp_ids = [row[0] for row in cursor.fetchall()]

        salaries = []
        for emp_id in emp_ids:
            for month in range(1, 6):
                salaries.append((emp_id, f"2026-0{month}-01", 8000.00 + (emp_id * 500)))
        cursor.executemany(
            "INSERT INTO salaries (emp_id, pay_date, salary) VALUES (?, ?, ?)",
            salaries
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
