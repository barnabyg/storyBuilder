"""Replay the study v1 measurement example without a model or a corpus download."""

from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from nde.blueprints import draft
from nde.blueprints.blueprint import parse, render
from nde.patterns import define
from nde.patterns.sources import read_manifest
from nde.patterns.structure import render_numbered
from nde.runs.prompts import load_template

ROOT = Path(__file__).resolve().parents[1]


def test_discovery_changes_only_sample_and_output() -> None:
    reference = define.load(ROOT / "configs/local/draft2-xhigh.yaml")
    pilot = define.load(ROOT / "configs/local/discovery.yaml")
    paths = {"manifest", "out_dir"}
    assert pilot.config.model_dump(exclude=paths) == reference.config.model_dump(exclude=paths)
    assert pilot.resolve(pilot.config.out_dir) != reference.resolve(reference.config.out_dir)
    assert len(read_manifest(pilot.resolve(pilot.config.manifest)).stories) == 50


def test_study_v1_profile_and_measurement_example() -> None:
    loaded = define.load(ROOT / "configs/local/draft2-xhigh.yaml")
    config = loaded.config
    assert config.prompt.label == "blueprint_draft@2"
    prompt = load_template(
        loaded.resolve(config.prompts_dir), config.prompt.template, config.prompt.version
    )
    # Public template digest. Recheck the exception when the study prompt changes.
    # pragma: allowlist nextline secret
    assert prompt.sha256 == "03947eba960e3905c9b7a39d202e7cc8f6c37728fb239e8b6487ffd82938b457"
    assert config.analyst.model == "koboldcpp/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002"
    assert config.providers[config.analyst.provider].api == "kobold-thinking"
    assert config.analyst.params == {
        "temperature": 0,
        "max_tokens": 24000,
        "reasoning_effort": "xhigh",
        "chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": "xhigh"},
    }
    assert (config.seed, config.max_repairs, config.budget.per_run_usd) == (2600, 2, 0)

    sample = yaml.safe_load((ROOT / "examples/blueprint-study-v1.yaml").read_text(encoding="utf-8"))
    paragraphs = sample["paragraphs"]
    messages = prompt.render(
        {"title": "The mill", "author": "Example", "story": render_numbered(paragraphs)}
    )
    assert "[4] That night Nell" in messages[-1]["content"]
    definition = draft.bounded(len(paragraphs), config.prompt.version).model_validate(
        sample["definition"]
    )
    reading = draft.read_draft(definition, paragraphs)
    assert reading.scenes == [(0, "setup"), (225, "inciting"), (500, "climax"), (750, "resolution")]
    assert reading.turns == [225, 500]
    assert reading.main_turn == reading.climax == 500
    assert reading.answered_at == 750
    assert reading.details == [(0, 500)]
    assert reading.twist is None
    assert reading.ending == "EH"
    assert (draft.BREAK_TOLERANCE, draft.POINT_TOLERANCE) == (50, 100)
    with pytest.raises(ValidationError):
        draft.schema(1).model_validate(sample["definition"])


def test_archived_sbf1_blueprint_still_round_trips() -> None:
    original = (ROOT / "data/blueprints/interlopers.sbf").read_text(encoding="utf-8")
    assert render(parse(original)) == original
