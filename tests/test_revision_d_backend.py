"""The D revision backend's released provenance and request forms.

Kept from the mixed D/E backend tests when the diffusion and corpus code, including
the E backend, was archived on 30 November 2026 (tag archive/diffusion-corpus-2026-11-30).
"""

import copy
import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nde.cli import main
from nde.plan.revision import RevisionPlanningParams
from tests.conftest import write_config
from tests.fake_openai import FakeOpenAI, Json, Reply, completion
from tests.stories import jsonl
from tests.test_plan_generation import config as plan_config


def lamp_plan() -> dict[str, Any]:
    """The tiny fixture checkpoint's own approved training annotation, as saved by the pilot."""
    text = "Ann saw the lamp.\n\n***\n\nAnn lit the lamp.\n"
    checksum = hashlib.sha256(text.encode("utf-8")).hexdigest()

    def scene(number: int, start: int, end: int) -> dict[str, Any]:
        span = {"source_id": "edition-1", "source_sha256": checksum, "start": start, "end": end}
        return {
            "id": f"lamp.scene-{number + 1}",
            "title": f"Moment {number}",
            "summary": "",
            "character_ids": ["ann"],
            "beats": [],
            "evidence": [span],
        }

    def state(kind: str, value: str) -> dict[str, Any]:
        unknown: dict[str, Any] = {
            "value": None,
            "status": "unknown",
            "confidence": None,
            "alternatives": [],
        }
        known: dict[str, Any] = {
            "value": value,
            "status": "known",
            "confidence": None,
            "alternatives": [],
        }
        return {
            "id": kind,
            "scene_id": "lamp.scene-1",
            "character_id": "ann",
            "kind": kind,
            "key": "lamp",
            "before": unknown,
            "after": known,
        }

    channels = ["setups", "payoff_links", "reveal_links", "knowledge_uses", "relationships"]
    channels += ["constraints", "arcs", "reader_affect", "tension", "themes", "motifs"]
    channels += ["motif_echoes", "discourse", "subtext"]
    return {
        "id": "fixture-plan",
        "schema_version": "1",
        "tier": "L",
        "title": "The Lamp",
        "characters": [{"id": "ann", "name": "Ann"}],
        "sources": [
            {
                "id": "edition-1",
                "title": "The Lamp",
                "text": text,
                "sha256": checksum,
                "provenance": "https://example.org/lamp",
                "span_basis": "unicode-codepoints-lf",
            }
        ],
        "scenes": [scene(0, 0, 19), scene(1, 22, 42)],
        "causal_links": [
            {
                "id": "cause",
                "kind": "causal",
                "cause_scene_id": "lamp.scene-1",
                "effect_scene_id": "lamp.scene-2",
            }
        ],
        "knowledge_facts": [
            {"id": "lamp-fact", "description": "The lamp is present", "initial_holder_ids": ["ann"]}
        ],
        "states": [state("goal", "light the lamp"), state("belief", "the lamp works")],
        **{key: [] for key in channels},
    }


SOURCE = lamp_plan()
DESCRIPTION = "knowledge_facts/lamp-fact/description"
TEXT = "A cracked lamp that still holds oil."
UNITS: dict[str, Any] = {
    "mask": {"units": ["states/belief/key", DESCRIPTION]},
    "locks": ["states/goal"],
}
type Mutation = Callable[[dict[str, Any]], None]


@pytest.fixture
def llm(fake_llm: FakeOpenAI, monkeypatch: pytest.MonkeyPatch) -> FakeOpenAI:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    return fake_llm


def run_config(
    tmp_path: Path,
    base_url: str,
    revision: dict[str, Any],
    backend: dict[str, Any] | None,
    plan: dict[str, Any] = SOURCE,
) -> dict[str, Any]:
    source = tmp_path / "source.json"
    if not source.exists():
        source.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    value = plan_config(base_url)
    value["plans"]["params"] = {
        "saved_plan": str(source),
        "revision": {"instruction": "Revise only the authorised units", **revision},
        **({} if backend is None else {"backend": backend}),
    }
    value["structured"] = {"max_repairs": 0}
    return value


def revise(tmp_path: Path, value: dict[str, Any], expected: int) -> Path | None:
    runs = tmp_path / "runs"
    before = set(runs.iterdir()) if runs.exists() else set[Path]()
    arguments = ["plan", "revise", str(write_config(tmp_path, value)), "--runs-dir", str(runs)]
    arguments += ["--cache", str(tmp_path / "cache.sqlite")]
    assert main([*arguments, "--ledger", str(tmp_path / "ledger.sqlite")]) == expected
    created = set(runs.iterdir()) - before if runs.exists() else set[Path]()
    return created.pop() if created else None


def mutated(plan_change: Mutation, source: dict[str, Any] = SOURCE) -> dict[str, Any]:
    plan = copy.deepcopy(source)
    plan_change(plan)
    return plan


def accepted_plan(plan: dict[str, Any]) -> None:
    plan["states"][1]["key"] = "lakp"
    plan["knowledge_facts"][0]["description"] = TEXT


def responder(plan: dict[str, Any]) -> Callable[[Json], Reply]:
    """D receives a complete candidate."""

    def reply(body: Json) -> Reply:  # noqa: ARG001 - every request gets the same candidate
        return completion(json.dumps(plan))

    return reply


def folder_of(run: Path) -> Path:
    [record] = jsonl(run / "plans.jsonl")
    return run / record["path"]


def provenance(folder: Path) -> dict[str, Any]:
    return json.loads((folder / "revisions/revision/provenance.json").read_text())


def test_omitted_backend_keeps_released_d_provenance_and_explicit_d_adds_metadata(
    tmp_path: Path, llm: FakeOpenAI
) -> None:
    llm.default = responder(mutated(accepted_plan))
    released = revise(tmp_path, run_config(tmp_path, llm.base_url, UNITS, None), 0)
    explicit = revise(tmp_path, run_config(tmp_path, llm.base_url, UNITS, {"kind": "d"}), 0)
    assert released is not None
    assert explicit is not None
    old, new = provenance(folder_of(released)), provenance(folder_of(explicit))
    assert list(old) == [
        "version",
        "status",
        "error",
        "revision",
        "before_sha256",
        "after_sha256",
        "changed_units",
        "lock_identities",
        "schema_sha256",
        "git_sha",
        "model",
        "prompt_sha256",
        "seed",
        "max_repairs",
        "brief",
        "calls",
    ]
    assert new.pop("backend") == {"version": "1", "kind": "d"}
    assert {**new, "calls": None} == {**old, "calls": None}
    assert (folder_of(released) / "plan.json").read_bytes() == (
        folder_of(explicit) / "plan.json"
    ).read_bytes()
    # The second run replays the cached call: identical work, no new provider spend.
    assert llm.call_count == 1
    assert json.loads((explicit / "alternatives.json").read_text())["backends"] == ["d"]


def test_existing_revision_requests_parse_without_a_backend() -> None:
    params = RevisionPlanningParams.model_validate(
        {
            "saved_plan": "plan.json",
            "revision": {"version": "1", "mask": {"channels": ["arcs"]}, "instruction": "x"},
        }
    )
    assert params.backend is None
    assert "backend" not in params.revision.model_dump()


def test_plan_command_reports_bad_evidence_but_not_internal_faults(
    tmp_path: Path,
    llm: FakeOpenAI,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    llm.default = responder(mutated(accepted_plan))
    run = revise(tmp_path, run_config(tmp_path, llm.base_url, UNITS, {"kind": "d"}), 0)
    assert run is not None
    # Malformed provenance is an inconsistent alternative, not a crash or a config error.
    path = folder_of(run) / "revisions/revision/provenance.json"
    record = json.loads(path.read_text())
    del record["seed"]
    path.write_text(json.dumps(record))
    capsys.readouterr()
    assert main(["plan", "alternatives", str(run)]) == 1
    [row] = json.loads(capsys.readouterr().out)["alternatives"]
    assert "provenance is malformed" in row["diagnostics"][0]
    # An unreadable saved report is a usage error with a message.
    (run / "alternatives.json").write_text("{")
    assert main(["plan", "alternatives", str(run)]) == 2
    assert "nde plan: saved alternatives evidence" in capsys.readouterr().err
    # An internal fault keeps its traceback instead of exiting like a config error.

    def fault(_plan: object) -> object:
        raise KeyError("internal")

    monkeypatch.setattr("nde.narrative.cli.validate_plan", fault)
    with pytest.raises(KeyError, match="internal"):
        main(["plan", "validate", str(tmp_path / "source.json")])
