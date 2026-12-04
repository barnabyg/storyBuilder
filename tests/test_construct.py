import json
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from nde.blueprints.brief_local import MODEL
from nde.blueprints.construct import Seed, generate
from nde.briefs import load_briefs

SEED = Seed(genre="drama", theme="loyalty", setting="ferry")


def draft() -> dict[str, object]:
    brief = load_briefs(Path(__file__).resolve().parents[1] / "benchmark", ("dev",))["brief-01"]
    event = {
        "event": "departure",
        "motivation": "duty",
        "cause": "tide",
        "knowledge_change": "none",
    }
    return {
        "brief": brief.model_dump(mode="json", exclude={"id", "split"}),
        "outline": {"events": [event, event], "climax": "choice", "resolution": "return"},
    }


def respond(monkeypatch: pytest.MonkeyPatch, answer: object) -> list[str]:
    requests: list[str] = []

    def post(url: str, **kwargs: object) -> httpx.Response:
        assert url == "http://127.0.0.1:5001/v1/chat/completions"
        assert not kwargs["trust_env"]
        assert not kwargs["follow_redirects"]
        requests.append(json.dumps(kwargs["json"]))
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "model": MODEL,
                "usage": {"prompt_tokens": 1, "completion_tokens": 2},
                "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(answer)}}],
            },
        )

    monkeypatch.setattr(httpx, "post", post)
    return requests


def test_independent_draws(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    requests = respond(monkeypatch, draft())
    first = generate(tmp_path, SEED, 1)
    assert generate(tmp_path / "again", SEED, 1) == first
    assert generate(tmp_path, SEED, 2).id != first.id
    with pytest.raises(FileExistsError):
        generate(tmp_path, SEED, 1)
    assert len(requests) == 3
    prompt = json.loads(requests[0])["messages"][0]["content"]
    assert json.loads(prompt.splitlines()[-3]) == SEED.model_dump()
    assert first.protagonist.name not in prompt
    assert "blueprint" not in prompt.lower()
    folder = tmp_path / first.id
    assert load_briefs(folder) == {first.id: first}
    assert (folder / "private/outline.json").is_file()
    assert len(list((folder / "dev").iterdir())) == 1


def test_reject_extras_and_record_bad_reply(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ValidationError):
        Seed.model_validate({**SEED.model_dump(), "premise": "given"})
    respond(monkeypatch, {})
    with pytest.raises(ValidationError):
        generate(tmp_path, SEED, 1)
    log = json.loads(next(tmp_path.glob("*/private/generate.json")).read_text())
    assert log["status"] == "failed"
    assert log["answer"] == "{}"
    assert log["usage"]["completion_tokens"] == 2
    assert not list(tmp_path.glob("*/dev/*.yaml"))
