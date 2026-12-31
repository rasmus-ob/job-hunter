import json
import os
import time
from typing import Any

import requests

URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-haiku-5-5"
MAX_ATTEMPTS = 5


class AiError(Exception):
    """The AI could not answer. The message can be shown to the user."""


def ask_ai(instructions: str, text: str, schema: dict[str, Any]) -> dict[str, Any]:
    """Send text to Claude and return its answer as a dict that follows the schema."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise AiError("ANTHROPIC_API_KEY saknas. Lägg den i filen .env.")

    try:
        response = _post(
            api_key,
            {
                "model": MODEL,
                "max_tokens": 16000,  # Includes the tokens Claude uses to think
                "system": instructions,
                "messages": [{"role": "user", "content": text}],
                "output_config": {"format": {"type": "json_schema", "schema": schema}},
            },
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


def _post(api_key: str, body: dict[str, Any]) -> requests.Response:
    """Send the question, and wait and try again while the API is busy."""
    headers = {"x-api-key": api_key, "anthropic-version": "2026-10-21"}

    for attempt in range(1, MAX_ATTEMPTS + 1):
        response = requests.post(URL, headers=headers, json=body, timeout=300)
        wait = response.headers.get("retry-after")
        # A 429 without retry-after means that the spending limit is reached, so waiting is no use
        busy = response.status_code == 529 or (response.status_code == 429 and wait)
        if not busy or attempt == MAX_ATTEMPTS:
            break
        time.sleep(float(wait) if wait else 2**attempt)

    return response


def error_message(response: requests.Response) -> str:
    """Describe an error from the API, with the API's own explanation if there is one."""
    try:
        details = response.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        details = "ingen förklaring"
    return f"Claude svarade med fel {response.status_code}: {details}"


def has_quote(text: str, quote: str) -> bool:
    """Check that something the AI quotes is in the text, so that nothing is made up."""
    quote = _simplify(quote)
    return bool(quote) and quote in _simplify(text)


def _simplify(text: str) -> str:
    """Keep only letters and digits, so that line breaks and quotation marks do not matter."""
    return " ".join("".join(c if c.isalnum() else " " for c in text.lower()).split())
