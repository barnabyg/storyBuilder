import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from nde.cli import main
from nde.patterns import answer_key, rules
from nde.patterns.skeleton import Skeleton, measures, problems
from nde.patterns.sources import SourceError, read_manifest, story_paragraphs
from nde.patterns.structure import Positions, StructuralDefinition, bounded
from tests.conftest import write_config
from tests.continuity_support import BRIEF, clean_audits, fake_continuity, plan_reply
from tests.fake_openai import FakeOpenAI, Json, Reply, completion
from tests.stories import last_user_message, run, stories, story_config

RAW = (
    "Front matter\n\nTHE STORY\n\nFirst line of the\nfirst paragraph.\n\n"
    "Second one.\n\nNEXT STORY\n"
)


def manifest_file(tmp_path: Path, raw: str = RAW, **changes: Any) -> Path:
    folder = tmp_path / "raw"
    folder.mkdir(exist_ok=True)
    (folder / "pg7.txt").write_text(raw, encoding="utf-8", newline="\n")
    entry = {
        "id": "tiny",
        "title": "The Story",
        "author": "A. Writer",
        "published": 1900,
        "kind": "test",
        "ebook": 7,
        "source": "https://example.invalid/pg7.txt",
        "licence_basis": "test fixture",
        "sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "start_line": 3,
        "end_line": 9,
    } | changes
    path = tmp_path / "manifest.yaml"
    path.write_text(yaml.safe_dump({"stories": [entry]}), encoding="utf-8")
    return path


def test_a_story_is_its_line_range_unwrapped_without_its_heading(tmp_path: Path) -> None:
    [source] = read_manifest(manifest_file(tmp_path)).stories

    assert story_paragraphs(source, tmp_path / "raw") == [
        "First line of the first paragraph.",
        "Second one.",
    ]


def test_a_changed_source_file_is_refused(tmp_path: Path) -> None:
    [source] = read_manifest(manifest_file(tmp_path, sha256="0" * 64)).stories

    with pytest.raises(SourceError, match="SHA-256"):
        story_paragraphs(source, tmp_path / "raw")


def scene(first: int, function: str = "setup", start: int = 1, end: int = 1) -> dict[str, Any]:
    return {
        "first_paragraph": first,
        "function": function,
        "summary": "Something happens.",
        "tension_start": start,
        "tension_end": end,
        "time_jump_before": "none",
    }


def definition(**changes: Any) -> dict[str, Any]:
    value: dict[str, Any] = {
        "central_question": "Will she leave?",
        "viewpoint": "close_third",
        "ending": "ironic",
        "protagonist_changes": True,
        "main_reversal_paragraph": 7,
        "climax_paragraph": 8,
        "scenes": [
            scene(1, "setup", 0, 1),
            scene(4, "complication", 1, 3),
            scene(6, "reversal", 3, 2),
            scene(8, "climax", 2, 4),
            scene(10, "resolution", 4, 1),
        ],
        "characters": [{"name": "Ann", "role": "protagonist", "first_paragraph": 1}],
        "reveals": [
            {
                "fact": "The ring is false.",
                "learner": "reader",
                "paragraph": 9,
                "withheld": True,
                "major": True,
            }
        ],
        "setups": [
            {
                "detail": "a ring",
                "planted_paragraph": 2,
                "payoff_paragraph": 9,
                "payoff": "ironic",
            }
        ],
    }
    return value | changes


TEN = [f"word {n} " * 5 for n in range(10)]


def test_citations_must_name_paragraphs_the_story_has() -> None:
    with pytest.raises(ValidationError, match=r"paragraphs \[12\] do not exist"):
        bounded(10).model_validate(definition(climax_paragraph=12))


def test_scenes_must_start_at_paragraph_one_and_move_forward() -> None:
    with pytest.raises(ValidationError, match="start at paragraph 1"):
        StructuralDefinition.model_validate(definition(scenes=[scene(2)]))
    with pytest.raises(ValidationError, match="increasing"):
        StructuralDefinition.model_validate(definition(scenes=[scene(1), scene(1)]))


def test_positions_are_shares_of_the_words_before_a_paragraph() -> None:
    positions = Positions(["one two", "three four five six", "seven eight"])

    assert [positions.at(n) for n in (1, 2, 3)] == [0, 0.25, 0.75]


def _measures(story: str = "s", **changes: Any) -> rules.Measures:
    return rules.measure(story, StructuralDefinition.model_validate(definition(**changes)), TEN)


def test_measures_put_every_position_on_the_same_scale() -> None:
    m = _measures()

    assert (m.first_turn, m.reversal, m.climax) == (0.3, 0.6, 0.7)
    assert m.peak == pytest.approx(0.8)
    assert m.releases_before_peak == 1
    assert m.setup_distance == pytest.approx(0.7)
    assert m.late_major_reveal
    assert m.scenes == 5


def test_a_range_rule_states_how_many_stories_fall_in_it() -> None:
    climaxes = [2, 3, 5, 6, 6, 7, 7, 8, 8, 9]
    rulebook = rules.build([_measures(f"s{n}", climax_paragraph=c) for n, c in enumerate(climaxes)])

    [climax] = [r for r in rulebook.rules if r.id == "climax"]
    assert (climax.low, climax.high) == (0.19, 0.71)
    assert climax.follow == 8
    assert climax.of == 10
    assert "The climax comes between 19% and 71% of the way through." in rules.render(rulebook)


def test_a_feature_most_stories_share_is_a_rule_and_a_rare_one_is_not() -> None:
    rulebook = rules.build(
        [_measures("a"), _measures("b"), _measures("c", main_reversal_paragraph=None)]
    )

    kinds = {r.id: r.kind for r in rulebook.rules}
    assert kinds["has_reversal"] == "feature"
    assert kinds["time_jump"] == "minority"


def test_model_observations_are_kept_apart_and_counted_against_known_stories() -> None:
    rulebook = rules.build([_measures("a"), _measures("b")])
    found = rules.Observations(
        observations=[rules.Observation(rule="It ends where it began.", stories=["a", "zzz"])]
    )

    observed = rules.with_observations(rulebook, found).observations

    assert [(r.statement, r.follow, r.of, r.checked) for r in observed] == [
        ("It ends where it began.", 1, 2, False)
    ]


def skeleton_scene(
    function: str, share: float, start: int, end: int, **changes: Any
) -> dict[str, Any]:
    value: dict[str, Any] = {
        "function": function,
        "share": share,
        "tension_start": start,
        "tension_end": end,
        "purpose": "Do its part.",
        "enters": [],
        "reveals": [],
    }
    return value | changes


def skeleton(**changes: Any) -> Skeleton:
    reveal = {"what": "the truth", "learner": "reader", "withheld": True, "major": True}
    value: dict[str, Any] = {
        "question": "Will the protagonist leave?",
        "viewpoint": "close_third",
        "ending": "ironic",
        "reversal_scene": 3,
        "climax_scene": 4,
        "scenes": [
            skeleton_scene("setup", 0.3, 0, 1, enters=["protagonist"]),
            skeleton_scene("complication", 0.2, 1, 3),
            skeleton_scene("reversal", 0.1, 3, 2),
            skeleton_scene("climax", 0.2, 2, 4),
            skeleton_scene("resolution", 0.2, 4, 1, reveals=[reveal]),
        ],
        "setups": [
            {
                "label": "S1",
                "what": "a keepsake",
                "plant_scene": 1,
                "payoff_scene": 5,
                "payoff": "ironic",
            }
        ],
    }
    return Skeleton.model_validate(value | changes)


WIDEN = 0.2


def _rulebook() -> rules.Rulebook:
    """A rulebook from five identical stories, its position ranges widened by `WIDEN`.

    The stories are 50 words long, so their rates per 1,000 words are opened up entirely.
    """
    rulebook = rules.build([_measures(f"s{n}") for n in range(5)])
    widened = [
        rule.model_copy(update={"low": 0, "high": 100})
        if rule.id.endswith("_per_1000_words")
        else rule.model_copy(update={"low": rule.low - WIDEN, "high": rule.high + WIDEN})
        if rule.low is not None and rule.high is not None and rule.high < 1
        else rule
        for rule in rulebook.rules
    ]
    return rulebook.model_copy(update={"rules": widened})


def test_a_skeleton_is_measured_like_a_story() -> None:
    values = measures(skeleton(), 2000)

    assert values["first_turn"] == pytest.approx(0.3)
    assert values["climax"] == pytest.approx(0.7)
    assert values["releases_before_peak"] == 1


def test_a_skeleton_that_fits_the_rulebook_has_no_problems() -> None:
    assert problems(skeleton(), _rulebook(), (5, 8), 2000) == []


def test_a_skeleton_outside_the_rulebook_or_brief_is_sent_back_with_reasons() -> None:
    late = skeleton(
        climax_scene=5,
        scenes=[
            skeleton_scene("setup", 0.5, 0, 1, enters=["protagonist"]),
            skeleton_scene("complication", 0.2, 1, 3),
            skeleton_scene("reversal", 0.1, 3, 2),
            skeleton_scene("escalation", 0.1, 2, 3),
            skeleton_scene("climax", 0.2, 3, 4),
        ],
    )

    found = problems(late, _rulebook(), (6, 8), 2000)

    assert "use 6 to 8 scenes, not 5" in found
    assert "the scene shares must add up to 1, not 1.10" in found
    assert any(p.startswith("The climax comes between") for p in found)


def test_the_answer_key_holds_the_three_approved_breakdowns() -> None:
    stories = answer_key.load_key()

    assert [s.id for s in stories] == ["owl-creek-bridge", "gift-of-the-magi", "lady-or-tiger"]
    for story in stories:
        assert story.paragraphs
        assert story.plan["scenes"]


def test_the_answer_key_passes_only_when_every_measure_meets_its_bar() -> None:
    def check(breaks: int, entries: int, links: int) -> answer_key.StoryCheck:
        return answer_key.StoryCheck(
            story="s",
            breaks=answer_key.Tally(matched=breaks, total=10),
            entries=answer_key.Tally(matched=entries, total=10),
            links=answer_key.Tally(matched=links, total=10),
            notes=[],
        )

    assert answer_key.decide([check(6, 7, 5)]).passed
    assert not answer_key.decide([check(5, 7, 5)]).passed
    assert not answer_key.decide([check(6, 6, 5)]).passed
    assert not answer_key.decide([check(6, 7, 4)]).passed


def define_config(tmp_path: Path, base_url: str, per_run: float = 1.0) -> Path:
    manifest = manifest_file(tmp_path)
    config: dict[str, Any] = {
        "seed": 1,
        "prompts_dir": str(Path(__file__).resolve().parents[1] / "prompts"),
        "manifest": str(manifest),
        "raw_dir": str(tmp_path / "raw"),
        "out_dir": str(tmp_path / "definitions"),
        # pragma: allowlist nextline secret - names a variable that holds a fake key
        "providers": {"fake": {"base_url": base_url, "api_key_env": "FAKE_API_KEY"}},
        "analyst": {"provider": "fake", "model": "fake-model", "params": {}},
        "prices": {"fake/fake-model": {"input_per_mtok": 0.1, "output_per_mtok": 0.2}},
        "budget": {"per_run_usd": per_run},
    }
    path = tmp_path / "define.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return path


def tiny_definition() -> dict[str, Any]:
    return definition(
        main_reversal_paragraph=None,
        climax_paragraph=2,
        scenes=[scene(1, "setup", 0, 2), scene(2, "climax", 2, 4)],
        reveals=[],
        setups=[],
    )


def test_define_saves_each_definition_and_skips_it_next_time(
    tmp_path: Path,
    fake_llm: FakeOpenAI,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    fake_llm.default = lambda _body: completion(json.dumps(tiny_definition()))
    config = define_config(tmp_path, fake_llm.base_url)
    args = ["patterns", "define", str(config), "--cache", str(tmp_path / "c.sqlite")]
    args += ["--ledger", str(tmp_path / "l.sqlite")]

    assert main(args) == 0
    assert main(args) == 0

    saved = json.loads((tmp_path / "definitions/tiny/definition.json").read_text("utf-8"))
    assert saved["source"]["id"] == "tiny"
    assert saved["climax_paragraph"] == 2
    assert fake_llm.call_count == 1
    assert "written 0, already saved 1" in capsys.readouterr().out


def _rulebook_file(tmp_path: Path) -> Path:
    path = tmp_path / "rulebook.json"
    path.write_text(_rulebook().model_dump_json(), encoding="utf-8")
    return path


def _skeleton_reply(scenes: int = 5) -> dict[str, Any]:
    value = skeleton().model_dump(mode="json")
    assert len(value["scenes"]) == scenes
    return value


def fake_patterned() -> Callable[[Json], Reply]:
    continuity = fake_continuity(clean_audits())

    def reply(body: Json) -> Reply:
        if "story architect" in str(body["messages"][0]["content"]):
            return completion(json.dumps(_skeleton_reply()))
        return continuity(body)

    return reply


def test_a_patterned_story_follows_its_checked_skeleton_scene_by_scene(
    tmp_path: Path, fake_llm: FakeOpenAI, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    fake_llm.default = fake_patterned()
    condition = {
        "name": "patterned",
        "pipeline": "patterned",
        "params": {"repair_tries": 0, "rulebook": str(_rulebook_file(tmp_path))},
    }
    config = story_config(fake_llm.base_url, [condition], briefs={"split": "dev", "ids": [BRIEF]})
    config["roles"]["critic"] = {"provider": "fake", "model": "fake-model", "params": {}}

    run_dir = run(tmp_path, config)

    [record] = stories(run_dir)
    assert record["status"] == "ok"
    folder = run_dir / record["path"]
    assert json.loads((folder / "skeleton.json").read_text("utf-8"))["climax_scene"] == 4
    plan_requests = [r for r in fake_llm.requests if "story planner" in str(r.body["messages"][0])]
    assert "Scene 4 [climax]: climax" in last_user_message(plan_requests[0].body)
    scenes = [
        last_user_message(r.body)
        for r in fake_llm.requests
        if "Now write scene" in last_user_message(r.body)
    ]
    assert "Now write scene 1 of 5, about 600 words" in scenes[0]
    assert "Now write scene 3 of 5, about 200 words" in scenes[2]
    assert "- This is the climax: the point of greatest intensity." in scenes[3]
    assert "- Plant, without drawing attention to it: a keepsake" in scenes[0]
    assert len(plan_reply()["scenes"]) == 5


def test_a_missing_rulebook_stops_the_run_before_any_call(
    tmp_path: Path, fake_llm: FakeOpenAI, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    condition = {
        "name": "patterned",
        "pipeline": "patterned",
        "params": {"rulebook": str(tmp_path / "absent.json")},
    }
    config = story_config(fake_llm.base_url, [condition], briefs={"split": "dev", "ids": [BRIEF]})
    config["roles"]["critic"] = {"provider": "fake", "model": "fake-model", "params": {}}

    path = write_config(tmp_path, config)

    assert main(["run", str(path), "--runs-dir", str(tmp_path / "runs")]) == 2
    assert fake_llm.call_count == 0
