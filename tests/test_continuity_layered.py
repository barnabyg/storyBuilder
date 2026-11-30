import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from nde.continuity.layers import (
    SHOW_RULE,
    LayeredPlan,
    StoryLayers,
    layers_model,
    problems,
)
from nde.continuity.plan import ContinuityPlan
from tests.continuity_support import (
    BRIEF,
    CONTINUITY,
    clean_audits,
    fake_continuity,
    plan_reply,
    result,
)
from tests.fake_openai import FakeOpenAI, Json, Reply, completion
from tests.stories import last_user_message, run, stories, story_config

LAYERED: dict[str, Any] = {"name": "layered", "pipeline": "layered"}


def scene_layers(number: int, **changes: Any) -> dict[str, Any]:
    layers: dict[str, Any] = {
        "tension_start": 1,
        "tension_end": 3,
        "tension_note": f"Scene {number} pressure builds.",
        "reader_feeling": "from curiosity to unease",
        "intentions": [
            {
                "character": "Elsie Marr",
                "openly_wants": "to keep the lamp lit",
                "privately_wants": "to leave the island",
            }
        ],
        "relationship_changes": [],
        "reveals": [],
        "subtext": None,
        "motifs": [],
    }
    return layers | changes


def layers_reply(scenes: int = 5) -> dict[str, Any]:
    entries = [scene_layers(number) for number in range(1, scenes + 1)]
    entries[1] = scene_layers(
        2,
        reveals=[
            {
                "learner": "Tom Reyes",
                "fact": "the lamp oil is nearly gone.",
                "how": "he reads the store log.",
            }
        ],
        relationship_changes=[
            {"between": ["Elsie Marr", "Tom Reyes"], "change": "trust falls after the log."}
        ],
        motifs=["the lamp"],
        subtext="Neither says the station may close.",
    )
    entries[-1] = scene_layers(scenes, tension_start=3, tension_end=1)
    return {
        "theme": "What do we owe a place that kept us?",
        "reader_journey": "from calm to dread to a quiet release",
        "motifs": [{"name": "the lamp", "meaning": "duty that outlives its use"}],
        "setups": [
            {
                "planted": "a spare wick in the drawer",
                "planted_in_scene": 1,
                "payoff": "the wick keeps the light going",
                "paid_off_in_scene": 4,
            }
        ],
        "scenes": entries,
    }


def clean_layer_check(scenes: int = 5) -> dict[str, Any]:
    readings = [
        {"scene": number, "tension_start": 1, "tension_end": 3, "why": "It builds."}
        for number in range(1, scenes)
    ]
    readings.append({"scene": scenes, "tension_start": 3, "tension_end": 1, "why": "It eases."})
    return {
        "scenes": readings,
        "items": [
            {"label": "R1", "paragraph": 3, "why": "He reads the log."},
            {"label": "C1", "paragraph": 4, "why": "She turns away."},
        ],
        "setups": [
            {"label": "S1", "planted_paragraph": 1, "payoff_paragraph": 7, "why": "Both shown."}
        ],
    }


CHECK_PHRASE = "For each planned R and C item"


def fake_layered(
    check: dict[str, Any] | None = None, layers: Callable[[], Reply] | None = None
) -> Callable[[Json], Reply]:
    continuity = fake_continuity(clean_audits() | {CHECK_PHRASE: check or clean_layer_check()})

    def reply(body: Json) -> Reply:
        if "story designer" in str(body["messages"][0]["content"]):
            return layers() if layers else completion(json.dumps(layers_reply()))
        return continuity(body)

    return reply


@pytest.fixture
def layered_llm(fake_llm: FakeOpenAI, monkeypatch: pytest.MonkeyPatch) -> FakeOpenAI:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    fake_llm.default = fake_layered()
    return fake_llm


def _config(fake: FakeOpenAI, *conditions: dict[str, Any]) -> dict[str, Any]:
    config = story_config(fake.base_url, list(conditions), briefs={"split": "dev", "ids": [BRIEF]})
    config["roles"]["critic"] = {"provider": "fake", "model": "fake-model", "params": {}}
    for condition in config["stories"]["conditions"]:
        condition["params"] = {"repair_tries": 0}
    return config


def _run_layered(tmp_path: Path, fake: FakeOpenAI) -> tuple[Path, Path]:
    run_dir = run(tmp_path, _config(fake, LAYERED))
    [record] = stories(run_dir)
    return run_dir, run_dir / record["path"]


def _scene_prompts(fake: FakeOpenAI) -> list[str]:
    return [
        last_user_message(r.body)
        for r in fake.requests
        if "Now write scene" in last_user_message(r.body)
    ]


def _flags(folder: Path, problem_type: str) -> list[dict[str, Any]]:
    return [f for f in result(folder)["flagged_problems"] if f["problem_type"] == problem_type]


def test_a_layered_story_keeps_its_layers_and_passes_its_checks(
    layered_llm: FakeOpenAI, tmp_path: Path
) -> None:
    run_dir, folder = _run_layered(tmp_path, layered_llm)

    assert stories(run_dir)[0]["status"] == "ok"
    kept = json.loads((folder / "layers.json").read_text(encoding="utf-8"))
    assert kept == layers_reply()
    assert result(folder)["flagged_problems"] == []
    assert (folder / "audits" / "round-0" / "layers.json").is_file()


def test_both_conditions_share_one_continuity_plan(layered_llm: FakeOpenAI, tmp_path: Path) -> None:
    run_dir = run(tmp_path, _config(layered_llm, CONTINUITY, LAYERED))

    folders = {record["condition"]: run_dir / record["path"] for record in stories(run_dir)}
    plans = {name: (folder / "plan.json").read_bytes() for name, folder in folders.items()}
    assert plans["continuity"] == plans["layered"]
    planner = [r for r in layered_llm.requests if "story planner" in str(r.body["messages"][0])]
    assert len(planner) == 1


def test_the_writer_gets_each_scenes_layers_as_plain_sentences(
    layered_llm: FakeOpenAI, tmp_path: Path
) -> None:
    _run_layered(tmp_path, layered_llm)

    scenes = _scene_prompts(layered_llm)
    assert len(scenes) == 5
    second = scenes[1]
    assert "- Tension: from 1 to 3 of 4. Scene 2 pressure builds." in second
    assert "- Elsie Marr openly wants to keep the lamp lit; privately, to leave the island" in (
        second
    )
    assert "- Tom Reyes learns that the lamp oil is nearly gone. How: he reads the store log." in (
        second
    )
    assert "- Between Elsie Marr and Tom Reyes: trust falls after the log." in second
    assert "- Left unsaid: Neither says the station may close." in second
    assert "The story's question: What do we owe a place that kept us?" in second
    assert "Plant this, without drawing attention to it: a spare wick" in scenes[0]
    assert "Pay this off: the wick keeps the light going" in scenes[3]
    for scene in scenes:
        assert SHOW_RULE in scene
        assert '"tension_start"' not in scene


def test_layers_naming_a_character_before_their_entry_go_back_for_repair(
    layered_llm: FakeOpenAI, tmp_path: Path
) -> None:
    early = layers_reply()
    early["scenes"][0]["intentions"].append(
        {"character": "Tom Reyes", "openly_wants": "to help", "privately_wants": None}
    )
    replies = iter([early, layers_reply()])
    layered_llm.default = fake_layered(layers=lambda: completion(json.dumps(next(replies))))

    run_dir, _ = _run_layered(tmp_path, layered_llm)

    designer = [r for r in layered_llm.requests if "story designer" in str(r.body["messages"][0])]
    assert len(designer) == 2
    assert "Tom Reyes, who does not enter until scene 2" in str(designer[1].body["messages"])
    assert stories(run_dir)[0]["status"] == "ok"


def test_the_checker_sees_every_layer_with_its_label(
    layered_llm: FakeOpenAI, tmp_path: Path
) -> None:
    _run_layered(tmp_path, layered_llm)

    [check] = [
        last_user_message(r.body)
        for r in layered_llm.requests
        if CHECK_PHRASE in last_user_message(r.body)
    ]
    assert "R1: Tom Reyes learns that the lamp oil is nearly gone." in check
    assert "C1: between Elsie Marr and Tom Reyes, trust falls after the log." in check
    assert "S1: a spare wick in the drawer (planted in scene 1); pays off in scene 4" in check
    assert "[1] Scene1 first" in check


def _with_check(**changes: Any) -> dict[str, Any]:
    return clean_layer_check() | changes


def test_a_scene_whose_tension_moves_the_wrong_way_is_flagged_at_its_end(
    layered_llm: FakeOpenAI, tmp_path: Path
) -> None:
    check = clean_layer_check()
    check["scenes"][2] = {"scene": 3, "tension_start": 3, "tension_end": 1, "why": "It eases."}
    layered_llm.default = fake_layered(check)

    _, folder = _run_layered(tmp_path, layered_llm)

    [flag] = _flags(folder, "missed_tension")
    assert flag["paragraph"] == 6
    assert "Scene 3 should take tension from 1 to 3" in flag["reason"]


def test_a_reveal_the_story_never_shows_is_flagged_in_its_scene(
    layered_llm: FakeOpenAI, tmp_path: Path
) -> None:
    check = _with_check(
        items=[
            {"label": "R1", "paragraph": None, "why": "Never shown."},
            {"label": "C1", "paragraph": 4, "why": "Shown."},
        ]
    )
    layered_llm.default = fake_layered(check)

    _, folder = _run_layered(tmp_path, layered_llm)

    [flag] = _flags(folder, "missed_layer")
    assert flag["paragraph"] == 3
    assert "the lamp oil is nearly gone" in flag["reason"]


def test_a_reveal_shown_in_the_wrong_scene_is_flagged_where_it_appears(
    layered_llm: FakeOpenAI, tmp_path: Path
) -> None:
    check = _with_check(
        items=[
            {"label": "R1", "paragraph": 1, "why": "He knows in scene 1."},
            {"label": "C1", "paragraph": 4, "why": "Shown."},
        ]
    )
    layered_llm.default = fake_layered(check)

    _, folder = _run_layered(tmp_path, layered_llm)

    [flag] = _flags(folder, "missed_layer")
    assert flag["paragraph"] == 1
    assert "planned for scene 2, but the story shows it in scene 1" in flag["reason"]


@pytest.mark.parametrize(
    ("setup", "problem_type", "paragraph"),
    [
        ({"planted_paragraph": None, "payoff_paragraph": 7}, "missing_setup", 1),
        ({"planted_paragraph": 1, "payoff_paragraph": None}, "missing_payoff", 7),
        ({"planted_paragraph": 7, "payoff_paragraph": 2}, "missing_payoff", 2),
    ],
)
def test_a_setup_that_is_never_planted_or_paid_off_in_order_is_flagged(
    layered_llm: FakeOpenAI,
    tmp_path: Path,
    setup: dict[str, Any],
    problem_type: str,
    paragraph: int,
) -> None:
    layered_llm.default = fake_layered(
        _with_check(setups=[{"label": "S1", "why": "As read."} | setup])
    )

    _, folder = _run_layered(tmp_path, layered_llm)

    [flag] = _flags(folder, problem_type)
    assert flag["paragraph"] == paragraph


def _plan() -> ContinuityPlan:
    return ContinuityPlan.model_validate(plan_reply())


def _layers(**changes: Any) -> StoryLayers:
    return StoryLayers.model_validate(layers_reply() | changes)


def test_layers_for_the_wrong_number_of_scenes_do_not_fit() -> None:
    layers = _layers(scenes=layers_reply()["scenes"][:4])

    assert problems(_plan(), layers) == ["give layers for exactly 5 scenes, not 4"]


def test_layers_must_name_known_people_and_motifs() -> None:
    entries = layers_reply()["scenes"]
    entries[0] = scene_layers(
        1,
        reveals=[{"learner": "Viktor Hale", "fact": "x.", "how": "y."}],
        motifs=["the bell"],
    )

    found = problems(_plan(), _layers(scenes=entries))

    assert found == [
        "scene 1 has a reveal for 'Viktor Hale', who has no character sheet",
        "scene 1 uses the motif 'the bell', which is not one of the story's motifs",
    ]


def test_a_reveal_for_the_reader_alone_needs_no_sheet() -> None:
    entries = layers_reply()["scenes"]
    entries[0] = scene_layers(1, reveals=[{"learner": "Reader", "fact": "x.", "how": "y."}])

    assert problems(_plan(), _layers(scenes=entries)) == []


def test_a_setup_must_pay_off_after_it_is_planted_and_within_the_story() -> None:
    late = layers_reply()["setups"][0] | {"paid_off_in_scene": 6}

    [problem] = problems(_plan(), _layers(setups=[late]))

    assert "planted in 1, paid off in 6" in problem


def test_the_layers_model_rejects_layers_that_do_not_fit_the_plan() -> None:
    model = layers_model(_plan())

    with pytest.raises(ValidationError, match="exactly 5 scenes"):
        model.model_validate(layers_reply(scenes=4))


def test_a_layered_plan_is_the_continuity_plan_with_its_layers() -> None:
    plan = LayeredPlan.join(_plan(), _layers())

    assert plan.model_dump(exclude={"layers"}) == _plan().model_dump()
    assert list(plan.labelled_items()) == ["R1", "C1"]
    assert list(plan.labelled_setups()) == ["S1"]
    assert plan.describe().startswith(_plan().describe())
