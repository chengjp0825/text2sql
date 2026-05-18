"""Reviewer client for DeepSeek API - validates and refines SQL."""

import logging
import os
import re
import requests
from datetime import date
from pathlib import Path
from typing import Optional

# Setup module logger that writes to shared log file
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


def extract_sql(text: str) -> str:
    """Extract the first SQL statement from mixed markdown text."""
    text = text.strip()
    # Remove code fences at start/end
    text = re.sub(r'^```sql\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'^```\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    # Remove markdown headers
    text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
    # Remove markdown emphasis
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    # Remove horizontal rules
    text = re.sub(r'^---+$', '', text, flags=re.MULTILINE)
    # Remove table rows
    text = re.sub(r'^\|.*\|$', '', text, flags=re.MULTILINE)
    # Remove bullet points
    text = re.sub(r'^[-*]\s+', '', text, flags=re.MULTILINE)
    # Find the first SQL statement (SELECT, INSERT, UPDATE, DELETE, etc.)
    sql_match = re.search(
        r'(SELECT|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER)\b.*?(?:;|$)',
        text,
        re.DOTALL | re.IGNORECASE
    )
    if sql_match:
        sql = sql_match.group(0).strip()
        # Remove trailing comment lines that are actually explanations
        lines = sql.split('\n')
        clean_lines = []
        for line in lines:
            if line.strip().startswith('--') and len(clean_lines) > 0:
                # Keep comment if it seems like a SQL inline comment
                if not any(c in line for c in ['**', '|', '：', ':']):
                    clean_lines.append(line)
            else:
                clean_lines.append(line)
        return '\n'.join(clean_lines).strip()
    return text.strip()


class ReviewerClient:
    """Client for DeepSeek API to validate and refine SQL."""

    def __init__(self) -> None:
        self.api_key: str = os.getenv("DEEPSEEK_API_KEY", "")
        self.base_url: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        self.model: str = "deepseek-v4-pro"

    def review_sql(self, sql: str, system_prompt: str) -> Optional[str]:
        """Review and refine SQL statement."""
        if not self.api_key:
            logger.warning("[REVIEWER] API key not set")
            return sql

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"请审查以下SQL:\n{sql}"}
            ],
            "temperature": 0.3
        }

        # Log request details (mask API key)
        safe_headers = {k: (v[:20] + "..." if k == "Authorization" else v) for k, v in headers.items()}
        logger.info(f"[REVIEWER] Request URL: {url}")
        logger.info(f"[REVIEWER] Request Headers: {safe_headers}")
        logger.info(f"[REVIEWER] Request Payload: {payload}")

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            logger.info(f"[REVIEWER] Response Status: {response.status_code}")
            logger.info(f"[REVIEWER] Raw Response: {response.text[:1000]}")

            response.raise_for_status()
            data = response.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            raw_result = content.strip() if content else None
            result = extract_sql(raw_result) if raw_result else None

            logger.info(f"[REVIEWER] Extracted SQL: {result}")
            return result if result else sql
        except Exception as e:
            logger.error(f"[REVIEWER] Error: {e}")
            return sql
