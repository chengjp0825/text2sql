"""Unit tests for agent/maker_client.py."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from unittest.mock import patch, MagicMock

import pytest

from agent.maker_client import MakerClient


class TestMakerClient:
    """Test cases for MakerClient class."""

    @pytest.fixture
    def client(self) -> MakerClient:
        """Create a MakerClient instance with fake API key."""
        c = MakerClient()
        c.api_key = "fake_test_key"
        return c

    def test_generate_sql_success(self, client: MakerClient, mock_maker_response: dict) -> None:
        """Test successful SQL generation."""
        with patch("agent.maker_client.requests.post") as mock_post:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_maker_response
            mock_response.raise_for_status.return_value = None
            mock_post.return_value = mock_response

            result = client.generate_sql(
                "查询A部门的员工",
                "你是一个SQL专家"
            )

            assert result == "SELECT * FROM employees WHERE department = 'A'"
            mock_post.assert_called_once()

    def test_generate_sql_returns_none_when_no_api_key(self) -> None:
        """Test returns None when API key is not set."""
        client = MakerClient()
        client.api_key = ""

        result = client.generate_sql("查询员工", "system prompt")
        assert result is None

    def test_generate_sql_returns_none_on_api_error(self, client: MakerClient) -> None:
        """Test returns None when API call fails."""
        with patch("agent.maker_client.requests.post") as mock_post:
            mock_post.side_effect = Exception("API Error")

            result = client.generate_sql("查询员工", "system prompt")
            assert result is None

    def test_generate_sql_with_complex_query(self, client: MakerClient) -> None:
        """Test SQL generation with complex query."""
        mock_response = {
            "choices": [
                {"message": {"content": "SELECT e.name, s.salary FROM employees e JOIN salaries s ON e.emp_id = s.emp_id WHERE s.pay_date >= '2026-01-01'"}}
            ]
        }
        with patch("agent.maker_client.requests.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.json.return_value = mock_response
            mock_resp.raise_for_status.return_value = None
            mock_post.return_value = mock_resp

            result = client.generate_sql(
                "查询2026年以来所有员工的工资",
                "system prompt"
            )

            assert "SELECT" in result
            assert "JOIN" in result
