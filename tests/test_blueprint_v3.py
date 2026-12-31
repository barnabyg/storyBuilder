from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from nde.blueprints import draft
from nde.blueprints.discovery_report import Entry, compare
from nde.blueprints.revision_report import disclosure, early, metrics
from nde.patterns.sources import read_manifest


def sample() -> dict[str, Any]:
    path = Path(__file__).resolve().parents[1] / "examples/blueprint-study-v1.yaml"
    data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))["definition"]
    del data["twist_paragraph"]
    return dict(
        data,
        inference_paragraph=2,
        inference_evidence="clue",
        confirmation_paragraph=3,
        confirmation_evidence="confirmation",
    )


def test_explanation_required_only_in_draft_four() -> None:
    data = sample()
    model = draft.bounded(4, 4)
    draft.bounded(4, 3).model_validate(data)
    with pytest.raises(ValidationError, match="explanation"):
        model.model_validate(data)
    data["payoffs"][0]["explanation"] = "  "
    with pytest.raises(ValidationError, match="explanation"):
        model.model_validate(data)
    data["payoffs"][0]["explanation"] = "The hairpin lets her open the lock."
    saved = model.model_validate(data).model_dump_json()
    assert model.model_validate_json(saved).model_dump(mode="json") == data
    data["payoffs"] = []
    model.model_validate(data)


def test_uncapped_round_trip_and_distinct_citations() -> None:
    data = sample()
    data["turns"].extend([data["turns"][0]] * 5)
    data["payoffs"] *= 6
    model = draft.bounded(4, 3)
    result = model.model_validate(data)
    assert result.model_dump(mode="json") == data
    assert model.model_validate_json(result.model_dump_json()) == result
    assert "confirmation_paragraph" in model.model_json_schema()["properties"]
    with pytest.raises(ValidationError):
        draft.bounded(4, 2).model_validate(data)


def test_same_point_unconfirmed_and_no_turn() -> None:
    data = sample()
    data.update(inference_paragraph=3, turns=[])
    model = draft.bounded(4, 3)
    assert draft.read_draft(model.model_validate(data), ["a"] * 4).main_turn is None
    data.update(confirmation_paragraph=None, confirmation_evidence=None)
    model.model_validate(data)
    data.update(inference_paragraph=None, inference_evidence=None)
    model.model_validate(data)


@pytest.mark.parametrize(
    "changes",
    [
        {"inference_paragraph": 4},
        {"confirmation_paragraph": 5},
        {"inference_evidence": None},
        {"confirmation_evidence": " "},
        {"payoffs": [{"detail": "backwards", "planted_paragraph": 3, "payoff_paragraph": 2}]},
    ],
)
def test_invalid_evidence(changes: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        draft.bounded(4, 3).model_validate(sample() | changes)


@pytest.mark.parametrize("version", [3, 4])
def test_comparison_omits_missing_turn_and_legacy_twist(version: int) -> None:
    source = read_manifest(
        Path(__file__).resolve().parents[1] / "data/manifest.discovery.yaml"
    ).stories[0]
    model = draft.DraftDefinitionV3 if version == 3 else draft.DraftDefinitionV4
    data = sample()
    data["payoffs"] = []
    a = Entry(source, ["word"] * 4, model.model_validate(data))
    b = Entry(source, a.text, model.model_validate(data | {"turns": []}))
    for left, right in ((a, b), (b, a), (b, b)):
        scores = compare(left, right)
        assert scores["Exact main turn"] is None
        assert scores["Twist presence"] is None
        assert scores["Twist timing when both present"] is None
    assert compare(a, a)["Exact main turn"] == 1


def test_comparison_keeps_disclosure_separate_and_filters_late_plants() -> None:
    data = sample()
    data["payoffs"].append({"detail": "late", "planted_paragraph": 4, "payoff_paragraph": 5})
    revised = draft.DraftDefinitionV3.model_validate(data)
    source = read_manifest(
        Path(__file__).resolve().parents[1] / "data/manifest.discovery.yaml"
    ).stories[0]
    entry = Entry(source, ["word"] * 5, revised)
    assert disclosure(revised) == "inference earlier"
    assert entry.reading().disclosure == (200, 400)
    assert early(entry).details == [(0, 400)]
    assert all(value == 1 for value in metrics(entry, entry).values())
    scores = draft.agreement(entry.reading(), entry.reading())
    assert scores["inference"] == scores["confirmation"] == 1
    legacy = entry.reading().model_copy(update={"disclosure": None, "twist": 400})
    mixed = draft.agreement(legacy, entry.reading())
    assert not {"inference", "confirmation", "twist"}.intersection(mixed)
