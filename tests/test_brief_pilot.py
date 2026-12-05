"""Exercise the complete pilot command with a tiny corpus and a loopback stand-in."""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml

from nde.blueprints import brief_pilot, development_report, pilot_owner, pilot_report
from nde.blueprints.brief_local import MODEL, URL
from nde.patterns.sources import read_manifest


@pytest.fixture
def output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = Path(__file__).resolve().parents[1]
    raw = tmp_path / ".nde/pattern-sources/raw"
    raw.mkdir(parents=True)
    data = b"Heading\nOriginal passage.\nEnd.\n"
    stories: list[dict[str, object]] = []
    for name in ("cask-of-amontillado", "tell-tale-heart", "open-window", "interlopers"):
        source = next(
            s for s in read_manifest(root / "data/manifest.patterns.yaml").stories if s.id == name
        )
        (raw / source.file_name).write_bytes(data)
        stories.append(
            {
                **source.model_dump(),
                "start_line": 1,
                "end_line": 3,
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
        target = tmp_path / "data/blueprints/core" / f"{name}.sbf"
        if name == "interlopers":
            target = tmp_path / "data/blueprints/interlopers-core.sbf"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((root / target.relative_to(tmp_path)).read_bytes())
    (tmp_path / "data/manifest.patterns.yaml").write_text(yaml.safe_dump({"stories": stories}))
    design = tmp_path / "examples/brief-pilot"
    design.mkdir(parents=True)
    for path in (root / "examples/brief-pilot").glob("*.json"):
        (design / path.name).write_bytes(path.read_bytes())
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["pilot", "out", "--run"])
    return tmp_path / "out"


def test_failed_attempts_count_once_and_are_never_replaced(
    output: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[int] = []

    def fail(url: str, **options: Any) -> httpx.Response:
        assert url == URL
        calls.append(options["json"]["seed"])
        raise httpx.ReadTimeout("interrupted")

    monkeypatch.setattr(httpx, "post", fail)
    for _ in range(2):
        with pytest.raises(SystemExit, match="Incomplete"):
            pilot_report.main()
    assert calls == list(range(13401, 13413))
    report = json.loads((output / "report.json").read_bytes())
    assert len(report["pairs"]) == 12
    assert report["usage"]["unknown_usage"] == 12
    assert report["proposals"]["method=seed"]["generation"] == {"failed": 4}


def test_development_freezes_independent_draws(
    output: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    requests: list[dict[str, Any]] = []

    def post(url: str, **options: Any) -> httpx.Response:
        assert url == URL
        requests.append(options["json"])
        return httpx.Response(400, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(sys, "argv", ["development", "out", "--run"])
    for _ in range(2):
        with pytest.raises(SystemExit, match="Incomplete"):
            development_report.main()
    assert [r["seed"] for r in requests] == list(range(13501, 13573))
    for index, request in enumerate(requests):
        assert request["max_tokens"] == 6000
        schema = request["response_format"]["json_schema"]["schema"]
        if index % 3 == 0:
            assert "markers" not in request["messages"][0]["content"]
            assert "mapping" not in json.dumps(schema)
        else:
            mapped = schema if index % 3 == 1 else schema["$defs"]["Mapped"]
            required = mapped["properties"]["mapping"]["required"]
            assert len(required) == (15, 15, 17, 13)[index // 3 % 4]
    assert len(json.loads((output / "report.json").read_bytes())["draws"]) == 72


def test_development_stops_on_outage_then_preserves_failed_call(
    output: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[int] = []

    def post(url: str, **options: Any) -> httpx.Response:
        calls.append(options["json"]["seed"])
        if len(calls) == 1:
            raise httpx.ConnectError("offline")
        return httpx.Response(400, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(sys, "argv", ["development", str(output), "--run"])
    with pytest.raises(RuntimeError, match="offline"):
        development_report.main()
    assert calls == [13501]
    with pytest.raises(SystemExit, match="Incomplete"):
        development_report.main()
    assert calls == list(range(13501, 13573))


def replies() -> dict[str, dict[str, Any]]:
    root = Path(__file__).resolve().parents[1]
    draft = json.loads((root / "examples/source-review/festival.json").read_bytes())
    mapping = {f"M{i}": {"event_number": 1, "detail": "private mapping"} for i in range(1, 16)}
    mapped = {**draft, "mapping": mapping}
    plan = dict.fromkeys(
        [
            "ending_obligations",
            "required_climax",
            "reversal",
            "motivations",
            "initial_circumstances",
            "forward_causal_check",
            "forward_knowledge_check",
        ],
        "private plan",
    )
    fit = dict.fromkeys(
        [
            "scene_boundaries_and_roles",
            "major_turns_and_reversal_setup",
            "climax_and_resolution",
            "motivation_and_causal_links",
        ],
        "event one",
    )
    evidence: dict[str, object] = {
        **fit,
        "fit": "partial",
        "forced_coincidences": [],
        "missing_evidence": [],
    }
    parallel = {"severity": "none", "uncertain": False, "evidence": "different events"}
    return {
        "Draft": draft,
        "Mapped": mapped,
        "Backwards": {
            "plan": {**plan, "dependencies": ["arrival"], "unresolved_conflicts": []},
            "final": mapped,
        },
        "Comparison": {"A": evidence, "B": evidence, "better_fit": "tie", "reason": "equal"},
        "Knowledge": {
            "traces": [
                {
                    "actor": "Rhea",
                    "action_and_required_fact": "invitation",
                    "earlier_source_or_gap": "meeting",
                    "verdict": "uncertain",
                }
            ]
        },
        "Assessment": {
            "shared_structure": "reversal",
            **dict.fromkeys(
                ["characters", "relationships", "devices", "revelations", "event_sequence"],
                parallel,
            ),
        },
        "Vote": {
            "preferred": "tie",
            **dict.fromkeys(
                [
                    "appeal",
                    "originality",
                    "motivation",
                    "dramatic_potential",
                    "thematic_integration",
                    "seed_fidelity",
                ],
                "equal",
            ),
        },
        "_Comparison": {"preferred": "A", "reason": "first"},
    }


def simulate_server(monkeypatch: pytest.MonkeyPatch, version: int) -> list[str]:
    answers = replies()
    if version >= 2:
        answers["SimpleBackwards"] = {
            "plan": {"ending": "return", "necessary_cause": "departure", "knowledge": "told"},
            "final": answers["Mapped"],
        }
        answers["ReaderVote"] = {
            **dict(answers["Vote"]),
            "plausibility": "credible",
            "unnecessary_complexity": "none",
        }
    if version == 3:
        answers["GradedVote"] = {**answers["ReaderVote"], "strength": "none"}
    calls: list[str] = []

    def post(url: str, **options: Any) -> httpx.Response:
        assert url == URL
        body = options["json"]
        prompt, schema = body["messages"][0]["content"].rsplit("\n", 1)
        name = json.loads(schema)["title"]
        calls.append(name)
        if name == "Draft":
            assert "markers" not in prompt
        if name not in {"Draft", "Mapped", "Backwards", "SimpleBackwards"}:
            assert body["reasoning_effort"] == "xhigh"
            assert "private mapping" not in prompt
            assert "private plan" not in prompt
        answer = answers[name]
        if version == 3 and name in {"Mapped", "SimpleBackwards"}:
            shape = json.loads(schema)
            mapped = shape if name == "Mapped" else shape["$defs"]["Mapped"]
            keys = mapped["properties"]["mapping"]["required"]
            answer.get("final", answer)["mapping"] = {
                key: {"event_number": 1, "detail": "private mapping"} for key in keys
            }
        content = json.dumps(answer)
        if version >= 2:
            content = content.replace('"happy"', '"Happy"')
        message = {"reasoning_content": "thinking", "content": content}
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "model": MODEL,
                "usage": {"prompt_tokens": 2, "completion_tokens": 1},
                "choices": [{"finish_reason": "stop", "message": message}],
            },
        )

    monkeypatch.setattr(httpx, "post", post)
    return calls


def test_resume_rebuilds_truncated_brief_from_saved_answer(
    output: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = simulate_server(monkeypatch, 3)
    design = brief_pilot.Design.model_validate_json(
        (brief_pilot.DESIGN / "development.json").read_bytes()
    )
    seed = brief_pilot.Seed.model_validate_json((brief_pilot.DESIGN / "garden.json").read_bytes())
    core = brief_pilot.CORES / "cask-of-amontillado.sbf"
    brief_pilot.construct_cell(output, seed, core, design, 13501)
    path = next(output.glob("seed/brief-*/dev/*.yaml"))
    original = path.read_bytes()
    path.write_bytes(original[:20])
    brief_pilot.construct_cell(output, seed, core, design, 13501)
    assert path.read_bytes() == original
    assert len(calls) == 3


@pytest.mark.parametrize("version", [1, 2, 3])
def test_complete_cross_and_blind_orders(
    output: Path, monkeypatch: pytest.MonkeyPatch, version: int
) -> None:
    calls = simulate_server(monkeypatch, version)
    command = development_report.main if version == 3 else pilot_report.main
    if version == 2:
        monkeypatch.setattr(sys, "argv", ["pilot", "out", "--run", "--repeat"])
    command()
    pilot_owner.prepare(output)
    command()
    report = json.loads((output / "report.json").read_bytes())
    assert report["complete"]
    if version == 3:
        assert len(calls) == report["usage"]["calls"] == 648
        assert calls.count("Knowledge") == 72
        development = json.loads((output / "development.json").read_bytes())
        assert development["contrasts"]["seed-direct"]["all"]["preference"] == {"tie": 24}
        assert len(list((output / "owner").glob("*.txt"))) == 72
        return
    assert len(calls) == report["usage"]["calls"] == 108
    assert calls.count("Knowledge") == 12
    assert report["pair_sides"]["method=direct"]["coherence"] == {"disagreement": 8}
    assert report["pair_sides"]["method=seed"]["preference"] == {"tie": 8}
    assert report["usage"]["prompt_tokens"] == 216
    assert report["usage"]["cost_usd"] == 0
    if version == 2:
        assert calls.count("ReaderVote") == 24
        assert calls.count("SimpleBackwards") == 4
        assert report["usage"]["ending_case_corrections"] == 12
        prompts = [
            json.loads(path.read_bytes())["request"]["messages"][0]["content"]
            for path in output.rglob("creative-*-v2.json")
        ]
        for packet in (output / "owner").glob("*.txt"):
            assert any(packet.read_text(encoding="utf-8") in prompt for prompt in prompts)
        for path in output.rglob("generate.json"):
            record = json.loads(path.read_bytes())
            assert '"Happy"' in record["answer"]
            assert record["ending_case_from"] == "Happy"
