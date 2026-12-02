import json
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from nde.blueprints import cli, roundtrip, turns
from nde.blueprints import codebook as cb
from nde.blueprints.blueprint import (
    Blueprint,
    BlueprintError,
    from_definition,
    parse,
    render,
    rows,
)
from nde.blueprints.decode import core, describe, scene_lines
from nde.cli import main
from nde.patterns.structure import StructuralDefinition
from tests.conftest import write_config
from tests.continuity_support import BRIEF, clean_audits, fake_continuity
from tests.fake_openai import FakeOpenAI, completion
from tests.stories import last_user_message, run, stories, story_config
from tests.test_patterns import (
    TEN,
    define_config,
    definition,
    scene,
    tiny_definition,
)

ENCODER = "fake/fake-model pattern_structure@1"


def encoded(**changes: Any) -> Blueprint:
    return from_definition(
        StructuralDefinition.model_validate(definition(**changes)),
        TEN,
        source="test-story",
        encoder=ENCODER,
    )


def test_encoding_keeps_structure_at_thousandths_and_drops_all_content() -> None:
    text = render(encoded())

    # TEN has ten paragraphs of equal length, so paragraph n starts at (n - 1) * 100.
    assert text.splitlines() == [
        "SBF1 W100 VC EI C1",
        "SRC test-story",
        f"ENC {ENCODER}",
        "SC 0-300 SU 0>1 J0",
        "EN 0 P1",
        "PL 100 #1",
        "SC 300-500 CO 1>3 J0",
        "SC 500-700 RV 3>2 J0",
        "MR 600",
        "SC 700-900 CL 2>4 J0",
        "CX 700",
        "RL 800 R W M",
        "PO 800 #1 I",
        "SC 900-1000 RE 4>1 J0",
    ]
    for content in ("Ann", "ring", "leave"):
        assert content not in text


def test_the_text_form_reads_back_and_flattens_to_one_row_per_marker() -> None:
    blueprint = encoded()

    assert parse(render(blueprint)) == blueprint
    table = rows(blueprint)
    assert len(table) == len(blueprint.markers)
    reveal = next(row for row in table if row["code"] == "RL")
    assert (reveal["start"], reveal["who"], reveal["held"], reveal["major"]) == (
        800,
        "R",
        True,
        True,
    )


def test_characters_are_coded_by_role_in_order_of_entry_and_learners_by_their_code() -> None:
    blueprint = encoded(
        characters=[
            {"name": "Ann Lee", "role": "protagonist", "first_paragraph": 1},
            {"name": "Bo", "role": "antagonist", "first_paragraph": 5},
            {"name": "Cy", "role": "antagonist", "first_paragraph": 3},
        ],
        reveals=[
            {"fact": "x", "learner": "Ann", "paragraph": 9, "withheld": False, "major": False},
            {"fact": "y", "learner": "Bo", "paragraph": 9, "withheld": False, "major": True},
            {"fact": "z", "learner": "Dee", "paragraph": 9, "withheld": True, "major": False},
        ],
    )

    lines = render(blueprint).splitlines()
    assert {"EN 0 P1", "EN 200 A1", "EN 400 A2"} <= set(lines)
    assert {"RL 800 P1", "RL 800 A2 M", "RL 800 U W"} <= set(lines)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (("SC 0-300 SU 0>1 J0", "SC 0-250 SU 0>1 J0"), "scenes must meet"),
        (("SC 0-300 SU 0>1 J0", "SC 0-300 XX 0>1 J0"), "unknown scene role XX"),
        (("PL 100 #1", "PL 100 #2"), "payoff #1 has no earlier plant"),
        (("CX 700", "MR 700"), "one climax"),
        (("SBF1 W100", "SBF9 W100"), "SBF1"),
        (("EN 0 P1", "EN 0 Z1"), "should match pattern"),
    ],
)
def test_a_malformed_blueprint_is_refused(change: tuple[str, str], message: str) -> None:
    text = render(encoded()).replace(*change)

    with pytest.raises(BlueprintError, match=message):
        parse(text)


def test_a_payoff_must_follow_its_plant() -> None:
    blueprint = encoded()
    data = blueprint.model_dump(mode="json")
    for marker in data["markers"]:
        if marker["code"] == "PL":
            marker["at"] = 900

    with pytest.raises(ValidationError, match="no earlier plant"):
        Blueprint.model_validate(data)


def test_a_blueprint_matches_itself_and_a_moved_climax_or_new_ending_fails() -> None:
    source = encoded()

    same = roundtrip.compare(source, source, "same")
    moved = roundtrip.compare(source, encoded(climax_paragraph=10), "moved")
    other_end = roundtrip.compare(source, encoded(ending="as_hoped"), "ending")

    assert same.passed
    assert same.breaks.rate == same.roles.rate == same.details.rate == 1.0
    assert moved.failures == ["climax"]
    assert other_end.failures == ["ending"]
    assert "| same | 4 of 4 (100%) | 4 of 4 (100%) |" in roundtrip.report(source, [same, moved])


def test_scene_breaks_and_details_match_within_their_tolerances() -> None:
    source = encoded()
    shifted = encoded(
        scenes=[
            scene(1, "setup", 0, 1),
            scene(5, "complication", 1, 3),
            scene(6, "reversal", 3, 2),
            scene(8, "climax", 2, 4),
            scene(10, "resolution", 4, 1),
        ]
    )

    result = roundtrip.compare(source, shifted, "shifted")

    # The break at 300 moved to 400, beyond the 50 allowed; the other three stay put.
    assert (result.breaks.matched, result.breaks.total) == (3, 4)
    assert (result.new_breaks.matched, result.new_breaks.total) == (3, 4)
    assert result.passed


def test_extra_scene_breaks_are_reported_but_do_not_fail_the_round_trip() -> None:
    source = encoded()
    split = encoded(
        scenes=[
            scene(1, "setup", 0, 1),
            scene(3, "setup", 1, 1),
            scene(4, "complication", 1, 3),
            scene(6, "reversal", 3, 2),
            scene(8, "climax", 2, 4),
            scene(10, "resolution", 4, 1),
        ]
    )

    result = roundtrip.compare(source, split, "split")

    assert (result.breaks.matched, result.breaks.total) == (4, 4)
    assert (result.new_breaks.matched, result.new_breaks.total) == (4, 5)
    assert result.passed


def test_the_planner_notes_describe_structure_without_content() -> None:
    blueprint = encoded()

    notes = describe(blueprint)

    assert "Ending: ironic: the answer comes about through the characters' own" in notes
    assert "The protagonist is changed by the end." in notes
    assert "This is the twist" not in notes
    assert "Scene 4: climax, from 70% for 20% of the story, tension 2 to 4" in notes
    assert "  At the start: The climax: the point of greatest intensity." in notes
    assert "  Midway: A fact comes out to the reader, held back until now; it changes" in notes
    assert "Plant detail #1 without drawing attention to it; it pays off in scene 4." in notes
    assert "Ann" not in notes
    assert scene_lines(blueprint, 3)[-1] == (
        "  Midway: The story's main reversal: the biggest turn in the protagonist's fortunes or "
        "relationships."
    )
    assert scene_lines(blueprint, 3, 3)[-1] == "  Midway: The story's main reversal."


def test_a_twist_ending_is_explained_and_its_reveal_marked() -> None:
    blueprint = encoded(
        ending="twist",
        reveals=[
            {"fact": "a", "learner": "reader", "paragraph": 5, "withheld": True, "major": True},
            {"fact": "b", "learner": "reader", "paragraph": 9, "withheld": True, "major": True},
            {"fact": "c", "learner": "reader", "paragraph": 10, "withheld": False, "major": True},
        ],
    )

    notes = describe(blueprint)

    assert "Ending: twist: a revelation held back until the end" in notes
    assert "irony, not a twist." in notes
    [marked] = [line for line in notes.splitlines() if "This is the twist" in line]
    assert marked.startswith("  Midway: A fact comes out to the reader, held back")
    # The last held-back major reveal, at 800, is in scene 4; the one at 400 is not marked.
    assert marked in scene_lines(blueprint, 4)


def test_without_explaining_the_ending_the_notes_are_version_2s() -> None:
    blueprint = encoded(
        ending="twist",
        reveals=[
            {"fact": "a", "learner": "reader", "paragraph": 9, "withheld": True, "major": True}
        ],
    )

    notes = describe(blueprint, 2)

    assert "Ending: twist. The protagonist is changed by the end." in notes
    assert "This is the twist" not in notes
    assert "This is the twist" not in "".join(scene_lines(blueprint, 4, 2))


def _blueprint_file(tmp_path: Path) -> Path:
    path = tmp_path / "test-story.sbf"
    path.write_text(render(encoded()), encoding="utf-8")
    return path


def test_a_decoded_story_follows_its_blueprint_scene_by_scene(
    tmp_path: Path, fake_llm: FakeOpenAI, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    fake_llm.default = fake_continuity(clean_audits())
    condition = {
        "name": "decoded",
        "pipeline": "decoded",
        "params": {"repair_tries": 0, "blueprint": str(_blueprint_file(tmp_path))},
    }
    config = story_config(fake_llm.base_url, [condition], briefs={"split": "dev", "ids": [BRIEF]})
    config["roles"]["critic"] = {"provider": "fake", "model": "fake-model", "params": {}}

    run_dir = run(tmp_path, config)

    [record] = stories(run_dir)
    assert record["status"] == "ok"
    folder = run_dir / record["path"]
    assert parse((folder / "blueprint.sbf").read_text("utf-8")) == encoded()
    plan_requests = [r for r in fake_llm.requests if "story planner" in str(r.body["messages"][0])]
    assert "Scene 4: climax, from 70% for 20%" in last_user_message(plan_requests[0].body)
    scenes = [
        last_user_message(r.body)
        for r in fake_llm.requests
        if "Now write scene" in last_user_message(r.body)
    ]
    assert "Now write scene 1 of 5, about 600 words" in scenes[0]
    assert "Now write scene 5 of 5, about 200 words" in scenes[4]
    assert "  At the start: The climax: the point of greatest intensity." in scenes[3]
    assert "never name the structure in the prose" in scenes[0]
    # The blueprint owns the ending: no prompt sees the brief's own.
    everything = [str(r.body["messages"]) for r in fake_llm.requests]
    assert not [text for text in everything if "The boat is lost" in text]
    ending = "Ending: set by the story's structure, not by this brief: ironic: the answer"
    assert ending in last_user_message(plan_requests[0].body)
    assert ending in scenes[0]


def test_a_missing_blueprint_stops_the_run_before_any_call(
    tmp_path: Path, fake_llm: FakeOpenAI, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    condition = {
        "name": "decoded",
        "pipeline": "decoded",
        "params": {"blueprint": str(tmp_path / "absent.sbf")},
    }
    config = story_config(fake_llm.base_url, [condition], briefs={"split": "dev", "ids": [BRIEF]})
    config["roles"]["critic"] = {"provider": "fake", "model": "fake-model", "params": {}}

    assert (
        main(["run", str(write_config(tmp_path, config)), "--runs-dir", str(tmp_path / "r")]) == 2
    )
    assert fake_llm.call_count == 0


def test_encode_then_round_trip_from_the_command_line(
    tmp_path: Path,
    fake_llm: FakeOpenAI,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    fake_llm.default = lambda _body: completion(json.dumps(tiny_definition()))
    config = define_config(tmp_path, fake_llm.base_url)
    calls = ["--cache", str(tmp_path / "c.sqlite"), "--ledger", str(tmp_path / "l.sqlite")]
    assert main(["patterns", "define", str(config), *calls]) == 0
    assert main(["blueprints", "encode", str(config), "tiny", "--out", str(tmp_path / "bp")]) == 0
    blueprint = tmp_path / "bp/tiny.sbf"
    assert (tmp_path / "bp/tiny.csv").read_text("utf-8").startswith("source,codebook,code,")
    story = tmp_path / "run/stories/decoded/brief-03/r1"
    story.mkdir(parents=True)
    (story / "story.md").write_text("First line of the first paragraph.\n\nSecond one.\n", "utf-8")
    (story / "plan.json").write_text(json.dumps({"title": "A New Story"}), "utf-8")
    again = story.parent / "r2"
    again.mkdir()
    (again / "story.md").write_text((story / "story.md").read_text("utf-8"), "utf-8")
    (again / "plan.json").write_text(json.dumps({"title": "A New Story"}), "utf-8")

    code = main(
        [
            "blueprints",
            "roundtrip",
            str(config),
            "--blueprint",
            str(blueprint),
            "--run",
            str(tmp_path / "run"),
            "--condition",
            "decoded",
            "--out",
            str(tmp_path / "trip"),
            *calls,
        ]
    )

    out = capsys.readouterr().out
    assert code == 0, out
    assert "| brief-03 | 1 of 1 (100%) | 1 of 1 (100%) |" in out
    assert "| brief-03-r2 | 1 of 1 (100%) |" in out
    assert "| tiny, encoded again (reference) |" in out
    assert (tmp_path / "trip/decoded-brief-03.sbf").is_file()
    assert (tmp_path / "trip/decoded-brief-03-r2.sbf").is_file()
    assert len(json.loads((tmp_path / "trip/roundtrip.json").read_text("utf-8"))) == 3
    # The define call; the two repetitions are the same request, so the second is cached;
    # then the source encoded again.
    assert fake_llm.call_count == 3


def test_scene_breaks_go_before_each_written_scene_even_after_repairs() -> None:
    scenes = [
        ["Ann waits at the gate.", "Rain falls."],
        ["Ben arrives at noon with the letter.", "He hands it over."],
        ["That night the house is quiet.", "Ann reads."],
    ]
    # A repair reworded the second scene's opening and split a paragraph.
    story = [
        "Ann waits at the gate.",
        "Rain falls.",
        "Ben arrives at noon with a letter.",
        "He hands it over.",
        "That night the house is quiet.",
        "Ann",
        "reads.",
    ]

    marked = cli.scene_marked(story, scenes)

    assert marked == [*story[:2], "* * *", *story[2:4], "* * *", *story[4:]]
    with pytest.raises(ValueError, match="scene 3's opening is not in the story"):
        cli.scene_marked(story[:4], scenes)


def test_the_round_trip_can_mark_the_written_scene_breaks(
    tmp_path: Path,
    fake_llm: FakeOpenAI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    fake_llm.default = lambda _body: completion(json.dumps(tiny_definition()))
    config = define_config(tmp_path, fake_llm.base_url)
    calls = ["--cache", str(tmp_path / "c.sqlite"), "--ledger", str(tmp_path / "l.sqlite")]
    assert main(["patterns", "define", str(config), *calls]) == 0
    assert main(["blueprints", "encode", str(config), "tiny", "--out", str(tmp_path / "bp")]) == 0
    story = tmp_path / "run/stories/decoded/brief-03/r1"
    (story / "attempts/1").mkdir(parents=True)
    (story / "attempts/1/scene-01.md").write_text("First line of the first paragraph.\n", "utf-8")
    (story / "attempts/1/scene-02.md").write_text("Second one.\n", "utf-8")
    (story / "story.md").write_text(
        "# A New Story\n\nFirst line of the first paragraph.\n\nSecond one.\n", "utf-8"
    )
    (story / "plan.json").write_text(json.dumps({"title": "A New Story"}), "utf-8")

    def trip(out: str, *extra: str) -> int:
        return main(
            [
                *["blueprints", "roundtrip", str(config)],
                *["--blueprint", str(tmp_path / "bp/tiny.sbf")],
                *["--run", str(tmp_path / "run"), "--condition", "decoded"],
                *["--out", str(tmp_path / out), "--scene-breaks", *extra, *calls],
            ]
        )

    trip("trip")

    assert (tmp_path / "trip/brief-03/story-with-breaks.md").read_text("utf-8") == (
        "First line of the first paragraph.\n\n* * *\n\nSecond one.\n"
    )
    # The define call, then the decoded story with its break as paragraph 2.
    assert "[2] * * *\n\n[3] Second one." in last_user_message(fake_llm.requests[1].body)
    # Another seed encodes the story and the source again, as new requests.
    calls_before = fake_llm.call_count
    trip("trip-seed", "--seed", "77")
    assert fake_llm.call_count == calls_before + 2
    assert [r.body["seed"] for r in fake_llm.requests[-2:]] == [77, 78]
    (story / "attempts/1/scene-02.md").write_text("Something else entirely.\n", "utf-8")
    calls_before = fake_llm.call_count
    assert trip("trip2") == 2
    assert fake_llm.call_count == calls_before


def test_a_main_reversal_and_a_later_twist_are_kept_as_two_turns() -> None:
    blueprint = encoded(
        ending="twist",
        reveals=[
            {"fact": "a", "learner": "reader", "paragraph": 9, "withheld": True, "major": True}
        ],
    )

    notes = describe(blueprint)

    assert "two big turns, and the story needs both: the main reversal, at 60% in scene 3" in notes
    assert "and the twist, at 80% in scene 4" in notes
    assert "The twist in scene 4 comes later and does not replace it." in notes
    assert "separate from the main reversal in scene 3" in "".join(scene_lines(blueprint, 4))
    assert "two big turns" not in describe(blueprint, 3)


def test_version_5_ties_the_central_question_to_the_twist() -> None:
    blueprint = encoded(
        ending="twist",
        reveals=[
            {"fact": "a", "learner": "reader", "paragraph": 9, "withheld": True, "major": True}
        ],
    )
    line = "The central question is the one the twist answers."

    assert describe(blueprint, 5).splitlines()[1].startswith(line)
    assert line not in describe(blueprint)
    assert line not in describe(encoded(ending="ironic"), 5)


def test_the_turns_check_reads_each_story_once_and_gives_a_verdict(
    tmp_path: Path,
    fake_llm: FakeOpenAI,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    answer = {
        "reversal_paragraph": 1,
        "reversal": "The rivals make peace.",
        "central_question": "Will they escape?",
        "ending": "twist",
        "ending_paragraph": 2,
        "ending_reason": "Wolves come, unforeseen.",
        "biggest_turn": "reversal",
    }
    fake_llm.default = lambda _body: completion(json.dumps(answer))
    config = define_config(tmp_path, fake_llm.base_url)
    raw = yaml.safe_load(config.read_text("utf-8"))
    config.write_text(
        yaml.safe_dump(raw | {"prompt": {"template": "blueprint_turns", "version": 1}}), "utf-8"
    )
    blueprint = tmp_path / "source.sbf"
    blueprint.write_text(render(encoded(ending="twist")), "utf-8")
    story = tmp_path / "run/stories/decoded/brief-03/r1"
    story.mkdir(parents=True)
    (story / "story.md").write_text("First line of the first paragraph.\n\nSecond one.\n", "utf-8")
    (story / "plan.json").write_text(json.dumps({"title": "A New Story"}), "utf-8")
    trip = tmp_path / "trip"
    trip.mkdir()
    (trip / "decoded-brief-03.sbf").write_text(render(encoded()), "utf-8")
    args = [
        "blueprints",
        "turns",
        str(config),
        "--blueprint",
        str(blueprint),
        "--set",
        "v4",
        str(tmp_path / "run"),
        str(trip),
        "--condition",
        "decoded",
        "--out",
        str(tmp_path / "turns"),
        "--cache",
        str(tmp_path / "c.sqlite"),
        "--ledger",
        str(tmp_path / "l.sqlite"),
    ]

    assert main(args) == 0
    out = capsys.readouterr().out
    assert "| v4 brief-03 | 0 | ET | 750 | reversal | yes | EI | 600 |" in out
    assert "1 of 1 decoded stories have both turns: the stories lack them." in out
    calls = len(fake_llm.requests)
    assert main(args) == 0
    assert len(fake_llm.requests) == calls


def test_the_turns_check_rejects_paragraphs_the_story_lacks() -> None:
    with pytest.raises(ValidationError):
        turns.bounded(2).model_validate(
            {
                "reversal_paragraph": 3,
                "reversal": "",
                "central_question": "Q?",
                "ending": "open",
                "ending_paragraph": 2,
                "ending_reason": "r",
                "biggest_turn": "neither",
            }
        )


def test_the_encoder_prompt_gives_the_codebook_ending_meanings() -> None:
    text = (Path(__file__).resolve().parents[1] / "prompts/pattern_structure/v2.yaml").read_text(
        "utf-8"
    )
    flat = " ".join(text.split())

    for name, meaning in cb.ENDING_MEANINGS.items():
        assert f'"{name}": {meaning}.' in flat


def test_meaning_notes_reach_the_planner_and_every_scene(
    tmp_path: Path, fake_llm: FakeOpenAI, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    fake_llm.default = fake_continuity(clean_audits())
    meaning = tmp_path / "meaning.txt"
    meaning.write_text("The central question is a danger question.\nA turn at 50%.\n", "utf-8")
    params = {
        "repair_tries": 0,
        "blueprint": str(_blueprint_file(tmp_path)),
        "meaning": str(meaning),
    }
    condition = {"name": "decoded", "pipeline": "decoded", "params": params}
    config = story_config(fake_llm.base_url, [condition], briefs={"split": "dev", "ids": [BRIEF]})
    config["roles"]["critic"] = {"provider": "fake", "model": "fake-model", "params": {}}

    run(tmp_path, config)

    plan_requests = [r for r in fake_llm.requests if "story planner" in str(r.body["messages"][0])]
    planner = last_user_message(plan_requests[0].body)
    assert "What the structure means:\nThe central question is a danger question." in planner
    scenes = [
        last_user_message(r.body)
        for r in fake_llm.requests
        if "Now write scene" in last_user_message(r.body)
    ]
    expected = "What the structure means: The central question is a danger question. A turn at 50%."
    assert all(expected in scene for scene in scenes)


def test_the_core_keeps_scenes_entries_turns_and_the_twist_only() -> None:
    data = Path(__file__).resolve().parents[1] / "data" / "blueprints"
    full = parse((data / "interlopers.sbf").read_text("utf-8"))
    kept = core(full)
    assert render(kept) == (data / "interlopers-core.sbf").read_text("utf-8")
    assert describe(kept).count("A fact comes out") == 1
