import json
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from nde.blueprints.brief_local import MODEL
from nde.blueprints.construct import Seed, generate
from nde.blueprints.screen_pair import anonymous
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


CORE = Path(__file__).resolve().parents[1] / "data/blueprints/core/cask-of-amontillado.sbf"


def mapped() -> dict[str, object]:
    return {
        **draft(),
        "mapping": {f"M{i}": {"event_number": 1, "detail": "departure"} for i in range(1, 16)},
    }


def test_actual_request_and_review_isolation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:

    requests = respond(monkeypatch, mapped())
    brief = generate(tmp_path, SEED, 1, CORE)
    assert "M15" in requests[0]
    for private in ("cask", "amontillado", "openai", "pattern_structure", "SRC ", str(CORE)):
        assert private not in requests[0]
    folder = tmp_path / brief.id
    assert CORE.name in (folder / "private/source.json").read_text()
    assert "M15" in (folder / "private/construction.json").read_text()
    assert json.loads(anonymous(folder)) == draft()


@pytest.mark.parametrize(
    "mapping", [{}, {f"M{i}": {"event_number": 3, "detail": "missing"} for i in range(1, 16)}]
)
def test_invalid_mapping(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mapping: dict[str, object]
) -> None:
    respond(monkeypatch, {**draft(), "mapping": mapping})
    with pytest.raises(ValueError, match="Mapping"):
        generate(tmp_path, SEED, 1, CORE)
    assert list(tmp_path.glob("*/private/failure.json"))
    assert not list(tmp_path.glob("*/dev/*.yaml"))


def test_backwards_private_plan_and_equal_allowances(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ValueError, match="assigned core"):
        generate(tmp_path, SEED, 1, backwards=True)
    plan = {
        "ending_obligations": "return",
        "required_climax": "choice",
        "reversal": "delay",
        "motivations": "duty",
        "initial_circumstances": "tide",
        "dependencies": ["needs ticket"],
        "forward_causal_check": "ticket purchased",
        "forward_knowledge_check": "saw timetable",
        "unresolved_conflicts": ["private uncertainty"],
    }
    requests = respond(monkeypatch, {"plan": plan, "final": mapped()})
    brief = generate(tmp_path, SEED, 1, CORE, backwards=True)
    folder = tmp_path / brief.id
    assert json.loads((folder / "private/plan.json").read_text()) == plan
    assert json.loads(anonymous(folder)) == draft()
    direct = respond(monkeypatch, mapped())
    assert generate(tmp_path, SEED, 1, CORE).id != brief.id
    baseline = respond(monkeypatch, draft())
    generate(tmp_path, SEED, 1)
    settings: list[dict[str, object]] = []
    for (request,) in (requests, direct, baseline):
        body = json.loads(request)
        body.pop("messages")
        settings.append(body)
    assert settings[0] == settings[1] == settings[2]
    assert CORE.stem not in requests[0]
