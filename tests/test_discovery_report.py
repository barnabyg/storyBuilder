from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from nde.blueprints.discovery_report import Entry, compare, exact, flags
from nde.blueprints.draft import DraftDefinitionV2
from nde.patterns.sources import read_manifest


def example() -> Entry:
    root = Path(__file__).resolve().parents[1]
    sample = yaml.safe_load((root / "examples/blueprint-study-v1.yaml").read_text(encoding="utf-8"))
    source = read_manifest(root / "data/manifest.discovery.yaml").stories[0]
    return Entry(
        source, sample["paragraphs"], DraftDefinitionV2.model_validate(sample["definition"])
    )


def test_exact_counts_each_citation_once() -> None:
    assert exact([2, 2], [2]) == 0.75
    assert exact([], []) == 1
    assert exact([], [2]) == 0
    assert exact([2], [3]) == 0


def test_conditional_timing_and_text_identity() -> None:
    a = example()
    ending = a.definition.ending.model_copy(update={"answered": False})
    b = replace(a, definition=a.definition.model_copy(update={"ending": ending}))
    scores = compare(a, b)
    assert scores["Twist presence"] == 1
    assert scores["Twist timing when both present"] is None
    assert scores["Answer timing when both answered"] is None
    assert scores["Identical definition"] == 0
    with pytest.raises(ValueError, match="Different texts"):
        compare(a, replace(b, text=["different edition"]))


def test_flags_preserve_uncertain_readings() -> None:
    entry = example()
    d = entry.definition
    assert not flags(entry)
    changed = d.model_copy(
        update={
            "central_question": d.central_question.model_copy(update={"answered_paragraph": 1}),
            "ending": d.ending.model_copy(update={"late_reveal": True}),
            "payoffs": [d.payoffs[0].model_copy(update={"planted_paragraph": 4})],
        }
    )
    assert set(flags(replace(entry, definition=changed))) == {
        "answer precedes question",
        "payoff precedes plant",
        "twist and late reveal differ",
        "plant after halfway in paragraph(s) 4",
    }
