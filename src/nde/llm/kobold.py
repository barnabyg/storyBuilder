"""Opt-in KoboldCpp thinking with a prompt schema and the server's tokenizer."""

from collections.abc import Mapping
from typing import Any

from nde.llm.client import ChatRequest, OpenAICompatibleClient
from nde.llm.errors import InvalidRequestError, TransientError


def final_answer(message: Mapping[str, object], finish: str | None) -> str:
    """An empty answer triggers ordinary bounded repair without echoing reasoning."""
    content = message.get("content")
    if finish != "stop" or not isinstance(content, str):
        return ""
    text = content.strip()
    thought = message.get("reasoning_content") or message.get("reasoning")
    if text.startswith("<think>"):
        thought, _, text = text.removeprefix("<think>").partition("</think>")
    if not isinstance(thought, str) or not thought.strip():
        return ""
    if any(tag in part for tag in ("<think>", "</think>") for part in (thought, text)):
        return ""
    return text.strip()


class KoboldThinkingClient(OpenAICompatibleClient):
    def _count(self, endpoint: str, prompt: str | None = None) -> int:
        url = str(self._http.base_url.copy_with(path="/api/extra/" + endpoint))
        response = (
            self._request("GET", url)
            if prompt is None
            else self._request("POST", url, body={"prompt": prompt})
        )
        try:
            return int(response.json()["value"])
        except (ValueError, KeyError, TypeError) as error:
            raise TransientError("invalid KoboldCpp token count") from error

    _answer = staticmethod(final_answer)

    def _body(self, request: ChatRequest) -> dict[str, Any]:
        body = request.body()
        # Reserve more than the measured 16 template tokens for two messages.
        # Recount repairs, which include the previous final answer and feedback.
        available = self._count("true_max_context_length") - sum(
            self._count("tokencount", m["content"]) + 32 for m in request.messages
        )
        if available <= 0:
            raise InvalidRequestError("prompt exceeds KoboldCpp context")
        body["max_tokens"] = min(available, body.get("max_tokens", available))
        return body
