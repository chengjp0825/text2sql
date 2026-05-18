"""Unit tests for agent/reviewer_client.py."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from unittest.mock import patch, MagicMock

import pytest

from agent.reviewer_client import ReviewerClient


class TestReviewerClient:
    """Test cases for ReviewerClient class."""

    @pytest.fixture
    def client(self) -> ReviewerClient:
        """Create a ReviewerClient instance with fake API key."""
        c = ReviewerClient()
        c.api_key = "fake_test_key"
        return c

    def test_review_sql_success(self, client: ReviewerClient, mock_reviewer_response: dict) -> None:
        """Test successful SQL review."""
        with patch("agent.reviewer_client.requests.post") as mock_post:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_reviewer_response
            mock_response.raise_for_status.return_value = None
            mock_post.return_value = mock_response

            sql = "SELECT * FROM employees WHERE department = 'A'"
            result = client.review_sql(sql, "审查系统提示")

            assert result == "SELECT * FROM employees WHERE department = 'A'"
            mock_post.assert_called_once()

    def test_review_sql_returns_original_on_no_api_key(self) -> None:
        """Test returns original SQL when API key is not set."""
        client = ReviewerClient()
        client.api_key = ""

        sql = "SELECT * FROM employees"
        result = client.review_sql(sql, "system prompt")

        assert result == sql

    def test_review_sql_returns_original_on_api_error(self, client: ReviewerClient) -> None:
        """Test returns original SQL when API call fails."""
        with patch("agent.reviewer_client.requests.post") as mock_post:
            mock_post.side_effect = Exception("API Error")

            sql = "SELECT * FROM employees"
            result = client.review_sql(sql, "system prompt")

            assert result == sql

    def test_review_sql_corrects_syntax(self, client: ReviewerClient) -> None:
        """Test SQL review corrects syntax errors."""
        corrected_response = {
            "choices": [
                {"message": {"content": "SELECT * FROM employees WHERE department = 'A'"}}
            ]
        }
        with patch("agent.reviewer_client.requests.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.json.return_value = corrected_response
            mock_resp.raise_for_status.return_value = None
            mock_post.return_value = mock_resp

            bad_sql = "SELEC * FORM employees"  # intentional typo
            result = client.review_sql(bad_sql, "审查系统提示")

            assert "SELECT" in result
            assert "FROM" in result
