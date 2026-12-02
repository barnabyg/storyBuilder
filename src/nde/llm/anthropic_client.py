"""A client for Anthropic's Messages API, behind the same interface as the OpenAI one.

Added 2 December 2026 for a one-day trial of Claude models as judge and writer. Configs
name Anthropic's own parameters (`max_tokens`, `effort`); `effort` goes into
`output_config`. Thinking is left to the model's default (adaptive on current models).
Anthropic takes no seed, so the seed stays only in the response cache's key. No refusal
fallback is set: a fallback would switch the model mid-experiment, so a refusal is
reported instead.
"""

import time
from typing import Any, cast

import anthropic
import httpx2
from anthropic.types import Message as AnthropicMessage
from anthropic.types import MessageParam

from nde.llm.client import ChatRequest, ChatResult, ListedModel
from nde.llm.errors import (
    AuthenticationError,
    ContentRefusedError,
    InvalidRequestError,
    ProviderError,
    RateLimitedError,
    TransientError,
)

# Anthropic's stop reasons, in the OpenAI terms the rest of the project reads.
_FINISH_REASONS = {"end_turn": "stop", "stop_sequence": "stop", "max_tokens": "length"}
_RETRYABLE_STATUSES = {408, 409, 529}
_TOO_MANY_REQUESTS = 429
_FIRST_SERVER_ERROR = 500
_AUTHENTICATION_STATUSES = {401, 403}
DEFAULT_MAX_TOKENS = 32000


def request_arguments(request: ChatRequest) -> dict[str, Any]:
    """The Messages API arguments for a chat request."""
    params = dict(request.params)
    effort = params.pop("effort", None)
    arguments: dict[str, Any] = {
        "model": request.model,
        "max_tokens": params.pop("max_tokens", DEFAULT_MAX_TOKENS),
        **params,
    }
    system = "\n\n".join(m["content"] for m in request.messages if m["role"] == "system")
    if system:
        arguments["system"] = system
    messages = cast(
        "list[MessageParam]",
        [
            {"role": "assistant" if m["role"] == "assistant" else "user", "content": m["content"]}
            for m in request.messages
            if m["role"] != "system"
        ],
    )
    arguments["messages"] = messages
    output_config: dict[str, Any] = {}
    if effort is not None:
        output_config["effort"] = effort
    if request.response_format is not None:
        schema = request.response_format.get("json_schema")
        if isinstance(schema, dict) and "schema" in schema:
            output_config["format"] = {"type": "json_schema", "schema": schema["schema"]}
    if output_config:
        arguments["output_config"] = output_config
    return arguments


def result_of(message: AnthropicMessage, latency: float) -> ChatResult:
    if message.stop_reason == "refusal":
        raise ContentRefusedError("the model declined the request")
    text = "".join(block.text for block in message.content if block.type == "text")
    usage = message.usage
    input_tokens = (
        usage.input_tokens
        + (usage.cache_creation_input_tokens or 0)
        + (usage.cache_read_input_tokens or 0)
    )
    return ChatResult(
        text=text,
        model=message.model,
        input_tokens=input_tokens,
        output_tokens=usage.output_tokens,
        finish_reason=_FINISH_REASONS.get(str(message.stop_reason), message.stop_reason),
        latency_s=latency,
    )


def _status_error(error: anthropic.APIStatusError) -> ProviderError:
    status = error.status_code
    text = f"HTTP {status}: {error.message}"
    if status == _TOO_MANY_REQUESTS:
        try:
            retry_after = float(error.response.headers["retry-after"])
        except (KeyError, ValueError):
            retry_after = None
        return RateLimitedError(text, status=status, retry_after_s=retry_after)
    if status >= _FIRST_SERVER_ERROR or status in _RETRYABLE_STATUSES:
        return TransientError(text, status=status)
    if status in _AUTHENTICATION_STATUSES:
        return AuthenticationError(text, status=status)
    return InvalidRequestError(text, status=status)


class AnthropicClient:
    """Calls the Messages API; failures raise the project's common ProviderError."""

    def __init__(
        self,
        base_url: str,
        *,
        api_key: str | None,
        timeout_s: float,
        http_client: httpx2.Client | None = None,
    ) -> None:
        # The base URL is always passed, so ANTHROPIC_BASE_URL in the environment never
        # redirects calls; the gateway does its own retries.
        self._client = anthropic.Anthropic(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_s,
            max_retries=0,
            http_client=http_client,
        )

    def close(self) -> None:
        self._client.close()

    def chat(self, request: ChatRequest) -> ChatResult:
        started = time.monotonic()
        try:
            # Streaming, so long outputs do not hit HTTP timeouts.
            with self._client.messages.stream(**request_arguments(request)) as stream:
                message = stream.get_final_message()
        except anthropic.APIStatusError as error:
            raise _status_error(error) from error
        except (anthropic.APITimeoutError, anthropic.APIConnectionError) as error:
            raise TransientError(f"connection failed: {error!r}") from error
        return result_of(message, time.monotonic() - started)

    def list_models(self) -> list[ListedModel]:
        try:
            return [ListedModel(id=m.id) for m in self._client.models.list()]
        except anthropic.APIStatusError as error:
            raise _status_error(error) from error
        except (anthropic.APITimeoutError, anthropic.APIConnectionError) as error:
            raise TransientError(f"connection failed: {error!r}") from error
