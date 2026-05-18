"""Unit tests for agent/workflow.py."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from agent.workflow import Workflow


class TestWorkflow:
    """Test cases for Workflow class."""

    @pytest.fixture
    def mock_maker(self) -> MagicMock:
        """Create a mock MakerClient."""
        mock = MagicMock()
        mock.generate_sql.return_value = "SELECT * FROM employees WHERE department = 'A'"
        return mock

    @pytest.fixture
    def mock_reviewer(self) -> MagicMock:
        """Create a mock ReviewerClient."""
        mock = MagicMock()
        mock.review_sql.return_value = "SELECT * FROM employees WHERE department = 'A'"
        return mock

    @pytest.fixture
    def mock_executor(self) -> MagicMock:
        """Create a mock Executor."""
        mock = MagicMock()
        df = pd.DataFrame({"name": ["张三", "李四"], "department": ["A", "A"]})
        mock.execute.return_value = (df, 2, "query")
        return mock

    @pytest.fixture
    def workflow(
        self,
        mock_maker: MagicMock,
        mock_reviewer: MagicMock,
        mock_executor: MagicMock
    ) -> Workflow:
        """Create a Workflow with mocked dependencies."""
        wf = Workflow()
        wf.maker = mock_maker
        wf.reviewer = mock_reviewer
        wf.executor = mock_executor
        return wf

    def test_run_success(self, workflow: Workflow) -> None:
        """Test successful workflow execution."""
        df, rowcount, op_type, sql = workflow.run("查询A部门员工")

        assert op_type == "query"
        assert rowcount == 2
        assert len(df) == 2
        assert "SELECT" in sql
        workflow.maker.generate_sql.assert_called_once()
        workflow.reviewer.review_sql.assert_called_once()
        workflow.executor.execute.assert_called_once()

    def test_run_uses_reviewed_sql(self, workflow: Workflow, mock_reviewer: MagicMock) -> None:
        """Test workflow uses reviewed SQL."""
        mock_reviewer.review_sql.return_value = "SELECT name FROM employees"

        df, rowcount, op_type, sql = workflow.run("查询员工姓名")

        assert sql == "SELECT name FROM employees"
        workflow.reviewer.review_sql.assert_called_once()

    def test_run_raises_on_maker_failure(self, mock_maker: MagicMock) -> None:
        """Test workflow raises error when maker fails."""
        mock_maker.generate_sql.return_value = None

        wf = Workflow()
        wf.maker = mock_maker

        with pytest.raises(ValueError, match="Failed to generate SQL"):
            wf.run("查询员工")

    def test_run_raises_on_reviewer_failure(
        self,
        mock_maker: MagicMock,
        mock_reviewer: MagicMock
    ) -> None:
        """Test workflow raises error when reviewer fails."""
        mock_maker.generate_sql.return_value = "SELECT * FROM employees"
        mock_reviewer.review_sql.return_value = None

        wf = Workflow()
        wf.maker = mock_maker
        wf.reviewer = mock_reviewer

        with pytest.raises(ValueError, match="Failed to review SQL"):
            wf.run("查询员工")

    def test_run_insert_operation(
        self,
        mock_maker: MagicMock,
        mock_reviewer: MagicMock,
        mock_executor: MagicMock
    ) -> None:
        """Test workflow with INSERT operation."""
        mock_maker.generate_sql.return_value = "INSERT INTO employees (name, department, level, hire_date) VALUES ('Test', 'C', 'Junior', '2024-01-01')"
        mock_reviewer.review_sql.return_value = "INSERT INTO employees (name, department, level, hire_date) VALUES ('Test', 'C', 'Junior', '2024-01-01')"
        mock_executor.execute.return_value = (None, 1, "insert")

        wf = Workflow()
        wf.maker = mock_maker
        wf.reviewer = mock_reviewer
        wf.executor = mock_executor

        df, rowcount, op_type, sql = wf.run("添加新员工")

        assert op_type == "insert"
        assert rowcount == 1
        assert df is None
