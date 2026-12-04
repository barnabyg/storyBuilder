"""Exercise structural screening at the saved draw and outgoing request boundaries."""

import json
import shutil
import sys
from pathlib import Path
from typing import Any

import httpx
import pytest

from nde.blueprints.brief_core import load_core
from nde.blueprints.brief_local import MODEL, URL, save
from nde.blueprints.structure_review import main, review

ROOT = Path(__file__).resolve().parents[1]
CORES = ROOT / "data/blueprints/core"
FIRST = CORES / "tell-tale-heart.sbf"
SECOND = CORES / "cask-of-amontillado.sbf"


@pytest.fixture
def draw(tmp_path: Path) -> Path:
    folder = tmp_path / "secret-origin"
    private = folder / "private"
    private.mkdir(parents=True)
    (folder / "dev").mkdir()
    shutil.copyfile(ROOT / "benchmark/dev/brief-01.yaml", folder / "dev/brief-01.yaml")
    save(private / "input.json", {"method": "backwards", "core": load_core(SECOND)})
    save(private / "construction.json", {"mapping": "private-claim"})
    events = [
        {"event": event, "motivation": "duty", "cause": "tide", "knowledge_change": "none"}
        for event in ("arrive", "discover log", "report log")
    ]
    save(private / "outline.json", {"events": events, "climax": "report", "resolution": "rescue"})
    return folder


def fit(vote: str) -> dict[str, object]:
    evidence = {
        "fit": "partial",
        "scene_boundaries_and_roles": "1 setup",
        "major_turns_and_reversal_setup": "2 discovery",
        "climax_and_resolution": "3 report",
        "motivation_and_causal_links": "2 enables 3",
        "forced_coincidences": [],
        "missing_evidence": ["no coda"],
    }
    return {"A": evidence, "B": evidence, "better_fit": vote, "reason": "event 3"}


TRACE = {
    "traces": [
        {
            "actor": "crew",
            "action_and_required_fact": "3 report log",
            "earlier_source_or_gap": "2 discovery",
            "verdict": "supported",
        }
    ]
}


def respond(
    monkeypatch: pytest.MonkeyPatch, output: Path, *replies: object
) -> list[dict[str, Any]]:
    answers = (json.dumps(reply) for reply in replies)
    requests: list[dict[str, Any]] = []

    def post(url: str, *, json: dict[str, Any], **options: object) -> httpx.Response:
        assert (output / "design.json").is_file()
        assert url == URL
        assert options["trust_env"] is False
        assert options["follow_redirects"] is False
        requests.append(json)
        answer = next(answers)
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "model": MODEL,
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"reasoning_content": "thought", "content": answer},
                    }
                ],
            },
        )

    monkeypatch.setattr(httpx, "post", post)
    return requests


def test_cli_blinds_orders_and_audits_independently(
    draw: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "result"
    requests = respond(monkeypatch, output, fit("B"), fit("A"), TRACE)
    monkeypatch.setattr(
        sys,
        "argv",
        ["review", str(draw), str(FIRST), str(SECOND), str(output), "--omit-event", "2"],
    )
    main()
    payloads: list[dict[str, Any]] = []
    for body in requests:
        assert body["reasoning_effort"] == "xhigh"
        assert body["chat_template_kwargs"]["enable_thinking"]
        assert len(body["messages"]) == 1
        prompt = body["messages"][0]["content"]
        for hidden in (
            "secret-origin",
            "private-claim",
            "backwards",
            "assigned",
            "brief-01",
            FIRST.stem,
            SECOND.stem,
            "discover log",
            "omit_event",
        ):
            assert hidden not in prompt
        payloads.append(
            json.loads(
                prompt.partition("Return only JSON matching this schema:")[0]
                .strip()
                .splitlines()[-1]
            )
        )
    forward, reverse, knowledge = payloads
    assert forward == {"story": knowledge, "A": load_core(FIRST), "B": load_core(SECOND)}
    assert reverse == {"story": knowledge, "A": load_core(SECOND), "B": load_core(FIRST)}
    assert set(knowledge) == {"brief", "outline"}
    assert "discover log" in (draw / "private/outline.json").read_text()
    design = json.loads((output / "design.json").read_bytes())
    assert design["omit_event"] == 2
    assert design["assigned"] == "second"
    report = json.loads((output / "result.json").read_bytes())
    assert report["fit"] == "assigned"
    assert report["knowledge"] == TRACE
    assert report["orders"]["forward-v1"]["assessment"]["B"]["missing_evidence"] == ["no coda"]
    assert not report["failures"]
    with pytest.raises(FileExistsError):
        review(draw, FIRST, SECOND, output)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("A", "B", "alternative"),
        ("A", "A", "disagreement"),
        ("tie", "tie", "tie"),
        ("tie", "B", "disagreement"),
        ("insufficient", "A", "insufficient"),
    ],
)
def test_fit_outcomes(
    draw: Path, monkeypatch: pytest.MonkeyPatch, a: str, b: str, expected: str
) -> None:
    output = draw.parent / "result"
    respond(monkeypatch, output, fit(a), fit(b), TRACE)
    assert review(draw, FIRST, SECOND, output)["fit"] == expected


def test_control_has_no_assignment_even_when_knowledge_fails(
    draw: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save(draw / "private/input.json", {"method": "seed"})
    output = tmp_path / "result"
    respond(monkeypatch, output, fit("A"), fit("B"), {"traces": []})
    report = review(draw, FIRST, SECOND, output)
    assert report["assigned"] is None
    assert report["fit"] == "first"
    assert report["knowledge"] is None
    assert report["failures"]


def test_failed_order_keeps_other_evidence_and_exits_nonzero(
    draw: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "result"
    respond(monkeypatch, output, {}, fit("B"), TRACE)
    monkeypatch.setattr(sys, "argv", ["review", str(draw), str(FIRST), str(SECOND), str(output)])
    with pytest.raises(SystemExit, match="Incomplete"):
        main()
    report = json.loads((output / "result.json").read_bytes())
    assert report["fit"] == "failed"
    assert list(report["orders"]) == ["reverse-v1"]
    assert list(report["failures"]) == ["forward-v1"]
    assert report["knowledge"] == TRACE
    log = json.loads((output / "forward-v1.json").read_bytes())
    assert log["answer"] == "{}"
    assert log["status"] == "failed"
    assert log["retries"] == 0
    assert log["cost_usd"] == 0
    assert log["usage"]["completion_tokens"] == 5
    assert log["elapsed_s"] >= 0


def test_invalid_design_rejected_before_judging(draw: Path, tmp_path: Path) -> None:
    output = tmp_path / "result"
    with pytest.raises(ValueError, match="distinct"):
        review(draw, SECOND, SECOND, output)
    with pytest.raises(ValueError, match="assigned core"):
        review(draw, FIRST, CORES / "desirees-baby.sbf", output)
    with pytest.raises(ValueError, match="outside"):
        review(draw, FIRST, SECOND, output, omit_event=0)
    assert not output.exists()
