"""
Fetch a stored OpenAI Responses API result by its ID.

Response IDs are logged to logs/openai_responses.jsonl on
every LLM call. Usage:

    uv run python retrieve_response.py <response_id>
    uv run python retrieve_response.py --last
"""

import json
import sys
from pathlib import Path

from openai import OpenAI

from app.config.settings import get_settings

LOG_PATH = Path("logs/openai_responses.jsonl")


def last_logged_response_id() -> str:
    if not LOG_PATH.exists():
        sys.exit(f"No log file found at {LOG_PATH}")

    lines = LOG_PATH.read_text().strip().splitlines()

    if not lines:
        sys.exit(f"{LOG_PATH} is empty")

    return json.loads(lines[-1])["response_id"]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)

    arg = sys.argv[1]
    response_id = last_logged_response_id() if arg == "--last" else arg

    client = OpenAI(api_key=get_settings().openai_api_key)

    response = client.responses.retrieve(response_id)

    print(response.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
