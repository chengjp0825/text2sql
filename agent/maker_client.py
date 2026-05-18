"""Maker client for MiniMax API - generates initial SQL draft."""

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
        return sql
    return text.strip()


class MakerClient:
    """Client for MiniMax API to generate SQL drafts."""

    def __init__(self) -> None:
        self.api_key: str = os.getenv("MINIMAX_API_KEY", "")
        self.base_url: str = os.getenv("MINIMAX_BASE_URL", "https://v2.aicodee.com/v1")
        self.model: str = "MiniMax-M2.7-highspeed"

    def generate_sql(self, user_input: str, system_prompt: str) -> Optional[str]:
        """Generate SQL draft from user input."""
        if not self.api_key:
            logger.warning("[MAKER] API key not set")
            return None

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ],
            "temperature": 0.3
        }

        # Log request details (mask API key)
        safe_headers = {k: (v[:20] + "..." if k == "Authorization" else v) for k, v in headers.items()}
        logger.info(f"[MAKER] Request URL: {url}")
        logger.info(f"[MAKER] Request Headers: {safe_headers}")
        logger.info(f"[MAKER] Request Payload: {payload}")

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            logger.info(f"[MAKER] Response Status: {response.status_code}")
            logger.info(f"[MAKER] Raw Response: {response.text[:1000]}")

            response.raise_for_status()
            data = response.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            raw_result = content.strip() if content else None
            result = extract_sql(raw_result) if raw_result else None

            logger.info(f"[MAKER] Extracted SQL: {result}")
            return result
        except Exception as e:
            logger.error(f"[MAKER] Error: {e}")
            return None
