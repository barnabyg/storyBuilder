import json

import httpx2
import pytest

from nde.llm.anthropic_client import AnthropicClient, request_arguments
from nde.llm.client import ChatRequest
from nde.llm.config import ProviderConfig
from nde.llm.errors import ContentRefusedError, InvalidRequestError, RateLimitedError
from nde.llm.gateway import Gateway

MODEL = "claude-opus-5-5"


def request(**params: object) -> ChatRequest:
    return ChatRequest(
        model=MODEL,
        messages=(
            {"role": "system", "content": "Be careful."},
            {"role": "user", "content": "Judge this."},
        ),
        seed=7,
        params=params,  # type: ignore[arg-type]
    )


def sse(text: str, stop_reason: str = "end_turn") -> bytes:
    events: list[tuple[str, object]] = [
        (
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": "msg_1",
                    "type": "message",
                    "role": "assistant",
                    "model": MODEL,
                    "content": list[object](),
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {"input_tokens": 12, "output_tokens": 1},
                },
            },
        ),
        (
            "content_block_start",
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
        ),
        (
            "content_block_delta",
            {
                "type": "content_block_delta",
                "index": 0,
                "delta": {"type": "text_delta", "text": text},
            },
        ),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        (
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": stop_reason, "stop_sequence": None},
                "usage": {"output_tokens": 30},
            },
        ),
        ("message_stop", {"type": "message_stop"}),
    ]
    return "".join(f"event: {e}\ndata: {json.dumps(d)}\n\n" for e, d in events).encode()


def client_answering(handler: "httpx2.MockTransport") -> AnthropicClient:
    return AnthropicClient(
        "https://api.anthropic.test",
        api_key="test-key",  # pragma: allowlist secret - a fake key for a mock server
        timeout_s=5,
        http_client=httpx2.Client(transport=handler),
    )


def test_requests_carry_the_system_prompt_effort_and_token_limit_but_no_seed() -> None:
    arguments = request(effort="high", max_tokens=16000)

    assert request_arguments(arguments) == {
        "model": MODEL,
        "max_tokens": 16000,
        "system": "Be careful.",
        "messages": [{"role": "user", "content": "Judge this."}],
        "output_config": {"effort": "high"},
    }


def test_a_streamed_reply_becomes_a_chat_result() -> None:
    seen: list[dict[str, object]] = []

    def handle(http_request: httpx2.Request) -> httpx2.Response:
        seen.append(json.loads(http_request.content))
        key = http_request.headers.get("x-api-key") or http_request.headers["authorization"]
        assert key.endswith("test-key")
        return httpx2.Response(
            200, content=sse("Story A."), headers={"content-type": "text/event-stream"}
        )

    result = client_answering(httpx2.MockTransport(handle)).chat(request(effort="high"))

    assert (result.text, result.model, result.finish_reason) == ("Story A.", MODEL, "stop")
    assert (result.input_tokens, result.output_tokens) == (12, 30)
    assert seen[0]["output_config"] == {"effort": "high"}
    assert "seed" not in seen[0]


def test_refusals_and_errors_map_to_the_projects_errors() -> None:
    def refuse(_request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200, content=sse("", "refusal"), headers={"content-type": "text/event-stream"}
        )

    def limited(_request: httpx2.Request) -> httpx2.Response:
        body = {"type": "error", "error": {"type": "rate_limit_error", "message": "slow down"}}
        return httpx2.Response(429, json=body, headers={"retry-after": "3"})

    def bad(_request: httpx2.Request) -> httpx2.Response:
        body = {"type": "error", "error": {"type": "invalid_request_error", "message": "no"}}
        return httpx2.Response(400, json=body)

    with pytest.raises(ContentRefusedError):
        client_answering(httpx2.MockTransport(refuse)).chat(request())
    with pytest.raises(RateLimitedError) as rate:
        client_answering(httpx2.MockTransport(limited)).chat(request())
    assert rate.value.retry_after_s == 3
    with pytest.raises(InvalidRequestError):
        client_answering(httpx2.MockTransport(bad)).chat(request())


def test_the_gateway_uses_the_anthropic_client_for_anthropic_providers() -> None:
    providers = {
        "anthropic": ProviderConfig(
            base_url="https://api.anthropic.com",
            api="anthropic",
            api_key_env="KEY",  # pragma: allowlist secret - a variable name
        ),
        "openai": ProviderConfig(base_url="https://api.openai.com/v1"),
    }
    gateway = Gateway(providers, {"KEY": "k", "ANTHROPIC_BASE_URL": "http://elsewhere"})
    try:
        client = gateway._client("anthropic")  # pyright: ignore[reportPrivateUsage]
        assert isinstance(client, AnthropicClient)
        assert str(client._client.base_url).startswith("https://api.anthropic.com")  # pyright: ignore[reportPrivateUsage]
        assert not isinstance(gateway._client("openai"), AnthropicClient)  # pyright: ignore[reportPrivateUsage]
    finally:
        gateway.close()
