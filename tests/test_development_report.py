"""Offline development reports preserve weak votes and repeated creative seeds."""

import json
from pathlib import Path

import pytest

from nde.blueprints import development_report
from nde.blueprints.brief_local import URL, save


@pytest.fixture
def study(tmp_path: Path) -> Path:
    save(
        tmp_path / "design.json",
        {
            "version": 3,
            "base": "fixture",
            "seeds": ["one", "two"],
            "cores": ["x", "y", "z"],
            "methods": ["seed", "direct"],
            "first_draw": 1,
            "allocation": "",
            "analysis": "",
            "review": "",
        },
    )
    return tmp_path


def votes(cell: Path, outcome: str, first: str, second: str) -> None:
    private = cell / "pairs/seed-direct/creative/private"
    private.mkdir(parents=True)
    save(
        private / "key.json",
        {"A": {"inputs": {"method": "direct"}}, "B": {"inputs": {"method": "seed"}}},
    )
    save(
        private / "result.json",
        {
            "outcome": outcome,
            "orders": {
                "forward": {
                    "preferred": "A" if outcome == "disagreement" else outcome,
                    "strength": first,
                },
                "reverse": {
                    "preferred": {"A": "B", "B": "A", "tie": "tie", "disagreement": "A"}[outcome],
                    "strength": second,
                },
            },
        },
    )


def test_each_seed_counts_once_and_removing_a_core_can_change_the_result(study: Path) -> None:
    votes(study / "one/x", "A", "clear", "clear")
    votes(study / "one/y", "A", "slight", "clear")
    votes(study / "one/z", "A", "slight", "slight")
    votes(study / "two/x", "B", "clear", "clear")
    votes(study / "two/y", "tie", "none", "none")
    assert not development_report.report(study)
    data = json.loads((study / "development.json").read_bytes())
    contrast = data["contrasts"]["seed-direct"]
    overall = contrast["all"]
    assert overall["preference"] == {
        "clear:direct": 1,
        "mixed:direct": 1,
        "slight:direct": 1,
        "clear:seed": 1,
        "tie": 1,
        "missing": 1,
    }
    assert overall["by_seed"]["one"]["net_clear"] == pytest.approx(-1 / 3)
    assert overall["by_seed"]["two"]["net_clear"] == 0.5
    assert overall["equal_seed_net_clear"] == pytest.approx(1 / 12)
    assert contrast["without_core"]["x"]["equal_seed_net_clear"] == 0
    assert contrast["by_core"]["z"]["by_seed"]["two"]["net_clear"] is None
    assert contrast["by_core"]["z"]["seeds_with_votes"] == 1
    assert data["complete"] is False
    assert data["pair_sides"]["method=direct"]["preference"] == {
        "clear:win": 1,
        "mixed:win": 1,
        "slight:win": 1,
        "clear:loss": 1,
        "tie": 1,
        "missing": 1,
    }


def test_order_conflict_and_shared_costs_survive_offline_rebuild(study: Path) -> None:
    cell = study / "one/x"
    votes(cell, "disagreement", "clear", "clear")
    shared = cell / "pairs/seed-direct/creative/private/creative-forward-v1.json"
    generation = cell / "seed/brief-01/private/generate.json"
    generation.parent.mkdir(parents=True)
    call = {
        "url": URL,
        "request": {},
        "retries": 0,
        "cost_usd": 0,
        "status": "valid",
        "elapsed_s": 10,
        "usage": {"prompt_tokens": 9, "completion_tokens": 3},
    }
    save(shared, call)
    save(generation, {**call, "usage": None, "status": "failed"})
    # A hard stop can strand either a partial or complete unpublished request.
    staged = generation.parent / "tmp12345678"
    staged.mkdir()
    save(staged / generation.name, call)
    (staged / shared.name).write_text("{")
    for _ in range(2):
        assert not development_report.report(study)
    data = json.loads((study / "development.json").read_bytes())
    assert data["contrasts"]["seed-direct"]["all"]["preference"] == {
        "disagreement": 1,
        "missing": 5,
    }
    assert data["usage"]["core=x"]["calls"] == 2
    assert data["usage"]["seed=one"]["completion_tokens"] == 3
    assert data["usage"]["method=direct"]["prompt_tokens"] == 4.5
    assert data["usage"]["method=seed"]["calls"] == 1.5
    assert data["usage"]["method=seed"]["unknown_usage"] == 1
    assert data["usage"]["method=seed"]["invalid_or_pending"] == 1
    assert data["usage"]["method=seed"]["elapsed_call_seconds"] == 15
    assert data["usage"]["method=direct"]["cost_usd"] == 0
    assert data["usage"]["core=z"]["calls"] == 0


def test_proposals_restore_absolute_fit_and_preserve_uncertain_copying(study: Path) -> None:
    cell = study / "one/x"
    fit = cell / "fit/direct"
    source = cell / "source/direct"
    fit.mkdir(parents=True)
    source.mkdir(parents=True)
    save(fit / "design.json", {"paths": ["x.sbf", "y.sbf"]})
    save(
        fit / "result.json",
        {
            "fit": "assigned",
            "knowledge": {"traces": [{"verdict": "uncertain"}, {"verdict": "leak"}]},
            "orders": {
                "forward-v1": {
                    "labels": {"A": "first", "B": "second"},
                    "assessment": {"A": {"fit": "partial"}, "B": {"fit": "poor"}},
                },
                "reverse-v1": {
                    "labels": {"A": "second", "B": "first"},
                    "assessment": {"A": {"fit": "partial"}, "B": {"fit": "partial"}},
                },
            },
        },
    )
    save(
        source / "result.json",
        {
            "inspect": ["devices"],
            "assessment": {
                "shared_structure": "reversal",
                "devices": {"severity": "none", "uncertain": True},
            },
        },
    )
    assert not development_report.report(study)
    data = json.loads((study / "development.json").read_bytes())
    draw = next(
        r for r in data["draws"] if (r["seed"], r["core"], r["method"]) == ("one", "x", "direct")
    )
    assert draw["alternative"] == "y"
    assert draw["cell_fit"] == "partial/partial"
    assert draw["alternative_fit"] == "poor/partial"
    assert draw["copying"] == "none, uncertain"
    assert draw["knowledge"] == "leak,uncertain"
    assert data["proposals"]["method=direct"]["cell_fit"] == {
        "partial/partial": 1,
        "missing/missing": 5,
    }
