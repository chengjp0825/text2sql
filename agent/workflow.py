"""Core workflow orchestrator - coordinates Maker -> Reviewer -> Executor."""

import logging
import os
from datetime import date
from pathlib import Path
from typing import Optional, Tuple

import pandas as pd

from agent.executor import Executor
from agent.maker_client import MakerClient
from agent.prompts import MAKER_SYSTEM_PROMPT, REVIEWER_SYSTEM_PROMPT
from agent.reviewer_client import ReviewerClient

# Setup logging to both console and file
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)
log_file = log_dir / f"workflow_{date.today().isoformat()}.log"

file_handler = logging.FileHandler(log_file, encoding="utf-8")
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(console_handler)


class Workflow:
    """Orchestrates the Text-to-SQL workflow."""

    def __init__(self, db_path: str = "database/enterprise.db") -> None:
        self.maker = MakerClient()
        self.reviewer = ReviewerClient()
        self.executor = Executor(db_path)

    def run(self, user_input: str) -> Tuple[Optional[pd.DataFrame], int, str, str]:
        """
        Run the full workflow.

        Returns:
            (DataFrame or None, rowcount, operation_type, sql)
        """
        logger.info(f"[WORKFLOW] User Input: {user_input}")

        sql = self.maker.generate_sql(user_input, MAKER_SYSTEM_PROMPT)
        if not sql:
            raise ValueError("Failed to generate SQL from maker")

        sql = self.reviewer.review_sql(sql, REVIEWER_SYSTEM_PROMPT)
        if not sql:
            raise ValueError("Failed to review SQL from reviewer")

        logger.info(f"[EXECUTOR] Executing SQL: {sql}")
        df, rowcount, op_type = self.executor.execute(sql)
        logger.info(f"[EXECUTOR] Result: {rowcount} rows affected, op_type={op_type}")

        return df, rowcount, op_type, sql

    def close(self) -> None:
        """Close all resources."""
        self.executor.close()
