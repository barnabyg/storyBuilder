"""Exercise the shared judge transport at the outgoing HTTP boundary."""

import json
from pathlib import Path

import httpx
import pytest
from pydantic import BaseModel, ValidationError

from nde.blueprints.brief_local import DENSE_MODEL, MODEL, Local, StudyInterruptedError


class Decision(BaseModel):
    reason: str


def test_resume_recovers_completed_response_before_rename(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sent = reply(
        monkeypatch, [{"finish_reason": "stop", "message": {"content": '{"reason":"ok"}'}}]
    )
    local = Local(tmp_path, 73, resume=True)
    first = local.ask("draw", "compare", Decision)
    path = tmp_path / "draw.json"
    completed = json.loads(path.read_bytes())
    path.rename(path.with_suffix(".pending"))
    path.write_text(
        json.dumps({"status": "started", "url": completed["url"], "request": completed["request"]})
    )
    assert local.ask("draw", "compare", Decision) == first
    assert json.loads(path.read_bytes()) == completed
    assert len(sent) == 1


def reply(
    monkeypatch: pytest.MonkeyPatch, choices: list[object], model: str = MODEL
) -> list[object]:
    sent: list[object] = []

    def post(url: str, **kwargs: object) -> httpx.Response:
        assert url == "http://127.0.0.1:5001/v1/chat/completions"
        assert kwargs["trust_env"] is False
        assert kwargs["follow_redirects"] is False
        sent.append(kwargs["json"])
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "model": model,
                "usage": {"prompt_tokens": 10, "completion_tokens": 20},
                "choices": choices,
            },
        )

    monkeypatch.setattr(httpx, "post", post)
    return sent


def test_replay_matches_sent_xhigh_request(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    message = {"reasoning_content": "private thinking", "content": '{"reason":"evidence"}'}
    sent = reply(monkeypatch, [{"finish_reason": "stop", "message": message}])
    judge = Local(tmp_path, 73, judge=True)
    assert judge.ask("order-v1", "compare", Decision).reason == "evidence"
    with pytest.raises(FileExistsError):
        judge.ask("order-v1", "compare", Decision)
    raw = (tmp_path / "order-v1.json").read_text()
    assert "private thinking" not in raw
    log = json.loads(raw)
    request = log["request"]
    assert sent == [request]
    assert request["seed"] == 73
    assert request["reasoning_effort"] == "xhigh"
    assert request["chat_template_kwargs"] == {"enable_thinking": True, "reasoning_effort": "xhigh"}
    assert log["answer"] == message["content"]
    assert log["status"] == "valid"
    assert log["cost_usd"] == 0
    assert log["retries"] == 0
    assert log["elapsed_s"] >= 0


@pytest.mark.parametrize(
    ("choices", "error"),
    [
        ([], IndexError),
        (
            [{"finish_reason": "stop", "message": {"content": '{"reason":"unverified"}'}}],
            ValueError,
        ),
        ([{"finish_reason": "length", "message": {"content": "partial"}}], ValueError),
        (
            [{"finish_reason": "stop", "message": {"reasoning": "thought", "content": "invalid"}}],
            ValidationError,
        ),
    ],
)
def test_failed_judgements_retain_usage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, choices: list[object], error: type[Exception]
) -> None:
    sent = reply(monkeypatch, choices)
    with pytest.raises(error):
        Local(tmp_path, 73, judge=True).ask("order-v1", "compare", Decision)
    log = json.loads((tmp_path / "order-v1.json").read_text())
    assert sent == [log["request"]]
    assert log["status"] == "failed"
    assert log["error"]
    assert log["usage"] == {"prompt_tokens": 10, "completion_tokens": 20}
    assert log["http_status"] == 200


def test_dense_replay_requires_explicit_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:

    local = Local(tmp_path, 73, resume=True)
    monkeypatch.setenv("NDE_BRIEF_MODEL", DENSE_MODEL)
    choices: list[object] = [
        {"finish_reason": "stop", "message": {"content": '{"reason":"saved"}'}}
    ]
    reply(monkeypatch, choices, DENSE_MODEL)
    assert local.ask("draw", "compare", Decision).reason == "saved"
    saved = json.loads((tmp_path / "draw.json").read_bytes())
    assert saved["request"]["model"] == "koboldcpp/Qwen3.8-27B-Q4_K_M"
    assert local.ask("draw", "compare", Decision).reason == "saved"
    monkeypatch.delenv("NDE_BRIEF_MODEL")
    with pytest.raises(StudyInterruptedError, match="Saved request differs"):
        local.ask("draw", "compare", Decision)
    reply(monkeypatch, choices)
    local.ask("fresh", "compare", Decision)
    fresh = json.loads((tmp_path / "fresh.json").read_bytes())
    assert fresh["request"]["model"] == "koboldcpp/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002"
