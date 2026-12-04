import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from pydantic import BaseModel

from nde.llm.cache import ResponseCache
from nde.llm.config import ModelBinding, ProviderConfig
from nde.llm.errors import InvalidRequestError
from nde.llm.gateway import CacheReplayError, Gateway, Prompt
from nde.llm.kobold import final_answer


@pytest.mark.parametrize("field", ["reasoning", "reasoning_content"])
def test_separate_reasoning(field: str) -> None:
    assert final_answer({"content": "answer", field: "private"}, "stop") == "answer"


def test_inline_reasoning() -> None:
    assert final_answer({"content": ' <think>{"wrong":1}</think> answer'}, "stop") == "answer"


@pytest.mark.parametrize(
    "content",
    [
        "answer",
        "<think>unfinished",
        "<think></think>answer",
        "<think>x</think>answer</think>",
        "<think>x</think>",
    ],
)
def test_missing_or_malformed_thinking(content: str) -> None:
    assert final_answer({"content": content}, "stop") == ""


def test_truncated_even_if_parseable() -> None:
    assert final_answer({"content": "{}", "reasoning": "x"}, "length") == ""


def test_repair_recounts_context_and_replays_only_final_answers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    sent: list[dict[str, Any]] = []

    def respond(_client: httpx.Client, request: httpx.Request, **_kwargs: object) -> httpx.Response:
        if request.url.path.endswith("true_max_context_length"):
            return httpx.Response(200, json={"value": 512})
        if request.url.path.endswith("tokencount"):
            return httpx.Response(200, json={"value": 40})
        sent.append(json.loads(request.content))
        message = {"reasoning_content": "private", "content": '{"answer":1}'}
        finish = "length" if len(sent) == 1 else "stop"
        return httpx.Response(
            200, json={"choices": [{"message": message, "finish_reason": finish}]}
        )

    class Answer(BaseModel):
        answer: int

    monkeypatch.setattr(httpx.Client, "send", respond)
    gateway = Gateway(
        {"thinking": ProviderConfig(base_url="http://localhost/v1", api="kobold-thinking")},
        environ={},
        cache=ResponseCache(tmp_path / "cache.sqlite"),
    )
    binding = ModelBinding(provider="thinking", model="qwen", params={"max_tokens": 24000})
    prompt = Prompt("test", 1, ({"role": "user", "content": "question"},))
    try:
        for _ in range(2):
            result = gateway.structured(binding, prompt, Answer, seed=1, max_repairs=1)
            assert result.value.answer == 1
            assert result.repaired
        assert [body["max_tokens"] for body in sent] == [440, 296]
        assert "private" not in json.dumps(sent)
        assert "response_format" not in sent[0]
        assert "JSON Schema" in sent[0]["messages"][0]["content"]
        assert gateway.cache_stats.hits == 2
        ordinary = Gateway(
            {"thinking": ProviderConfig(base_url="http://localhost/v1")},
            environ={},
            cache=gateway.cache,
        )
        with pytest.raises(CacheReplayError, match="no cached response"):
            ordinary.complete(binding, gateway.history[0].prompt, seed=1, cache_only=True)
        with pytest.raises(InvalidRequestError, match="context"):
            gateway.complete(binding, Prompt("long", 1, prompt.messages * 8), seed=1)
    finally:
        gateway.close()
