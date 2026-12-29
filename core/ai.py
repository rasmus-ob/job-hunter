import json
import os
from typing import Any

import requests

URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-haiku-5-5"


class AiError(Exception):
    """The AI could not answer. The message can be shown to the user."""


def ask_ai(instructions: str, text: str, schema: dict[str, Any]) -> dict[str, Any]:
    """Send text to Claude and return its answer as a dict that follows the schema."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise AiError("ANTHROPIC_API_KEY saknas. Lägg den i filen .env.")

    try:
        response = requests.post(
            URL,
            headers={"x-api-key": api_key, "anthropic-version": "2026-10-21"},
            json={
                "model": MODEL,
                "max_tokens": 16000,  # Includes the tokens Claude uses to think
                "system": instructions,
                "messages": [{"role": "user", "content": text}],
                "output_config": {"format": {"type": "json_schema", "schema": schema}},
            },
            timeout=300,
        )
        response.raise_for_status()
        answer = response.json()
    except requests.HTTPError as error:
        raise AiError(error_message(error.response)) from error
    except requests.RequestException as error:
        raise AiError("Kunde inte få svar från Claude.") from error

    # Any other stop reason is a refusal or a cut-off answer
    if answer["stop_reason"] != "end_turn":
        raise AiError(f"Claude gav inget fullständigt svar ({answer['stop_reason']}).")

    try:
        return json.loads("".join(b["text"] for b in answer["content"] if b["type"] == "text"))
    except json.JSONDecodeError as error:
        raise AiError("Claudes svar gick inte att läsa.") from error


def error_message(response: requests.Response) -> str:
    """Describe an error from the API, with the API's own explanation if there is one."""
    try:
        details = response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        details = "ingen förklaring"
    return f"Claude svarade med fel {response.status_code}: {details}"
