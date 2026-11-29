import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nde.cli import main
from nde.continuity.damage import swap_scenes, targets
from nde.continuity.story import NumberedStory
from nde.eval.batch import Judgement, StoryScores, read_view, record_judgement
from nde.eval.judges import JudgeRecord, Order
from nde.eval.review import consistent, judge_preference, panel_preference
from tests.conftest import REPO
from tests.continuity_support import BRIEF, CONTINUITY, fake_continuity
from tests.fake_openai import FakeOpenAI, Json, Reply, completion
from tests.stories import last_user_message, run, stories, story_config


def _record(judge: str, pair: int, order: str, preferred: str | None) -> JudgeRecord:
    return JudgeRecord(
        judge=judge,
        family=judge,
        mode="pairwise",
        pair=pair,
        order=order,  # type: ignore[arg-type]
        preferred=preferred,  # type: ignore[arg-type]
        strength=None if preferred is None else 2,
        error=None if preferred is not None else "invalid",
    )


def _latest(*records: JudgeRecord) -> dict[tuple[str, int, str], JudgeRecord]:
    return {(r.judge, r.pair, r.order or ""): r for r in records}


def test_the_panel_prefers_a_story_only_when_every_judge_does_in_both_orders() -> None:
    agreed = _latest(
        _record("x", 1, "AB", "A"),
        _record("x", 1, "BA", "A"),
        _record("y", 1, "AB", "A"),
        _record("y", 1, "BA", "A"),
    )
    assert panel_preference(agreed, ["x", "y"], 1) == "A"


@pytest.mark.parametrize(
    "records",
    [
        # One judge flips with the order.
        [("x", "AB", "A"), ("x", "BA", "A"), ("y", "AB", "A"), ("y", "BA", "B")],
        # The judges disagree.
        [("x", "AB", "A"), ("x", "BA", "A"), ("y", "AB", "B"), ("y", "BA", "B")],
        # A verdict is invalid.
        [("x", "AB", "A"), ("x", "BA", "A"), ("y", "AB", "A"), ("y", "BA", None)],
        # A verdict is missing.
        [("x", "AB", "A"), ("x", "BA", "A"), ("y", "AB", "A")],
    ],
)
def test_anything_short_of_full_agreement_is_a_tie(
    records: list[tuple[str, str, str | None]],
) -> None:
    latest = _latest(*(_record(judge, 1, order, pick) for judge, order, pick in records))

    assert panel_preference(latest, ["x", "y"], 1) is None


def test_a_judge_that_flips_with_the_order_has_no_preference() -> None:
    latest = _latest(_record("x", 1, "AB", "A"), _record("x", 1, "BA", "B"))

    assert judge_preference(latest, "x", 1) is None


def _story(scenes: int = 5, per_scene: int = 2, *, short: int = 0) -> NumberedStory:
    """Paragraphs "S<scene>P<n>" of 20 words; the first `short` in each scene have one."""
    paragraphs = [
        f"S{s}P{p}" + ("" if p <= short else " word" * 19)
        for s in range(1, scenes + 1)
        for p in range(1, per_scene + 1)
    ]
    labels = [s for s in range(1, scenes + 1) for _ in range(per_scene)]
    return NumberedStory(tuple(paragraphs), tuple(labels))


def test_a_scene_swap_moves_two_neighbouring_middle_scenes_and_keeps_every_paragraph() -> None:
    for seed in range(20):
        swapped, (first, second) = swap_scenes(_story(), seed)

        assert second == first + 1
        assert first > 1
        assert second < 5
        assert sorted(swapped.paragraphs) == sorted(_story().paragraphs)
        assert swapped.paragraphs[:2] == _story().paragraphs[:2]
        assert swapped.paragraphs[-2:] == _story().paragraphs[-2:]
        assert swapped.paragraphs != _story().paragraphs


def test_a_story_too_short_to_swap_middle_scenes_is_refused() -> None:
    with pytest.raises(ValueError, match="at least 4 scenes"):
        swap_scenes(_story(scenes=3), 1)


def test_a_knowledge_leak_cites_a_fact_from_a_scene_at_least_two_later() -> None:
    story = _story(scenes=6)
    for seed in range(20):
        [target], context = targets(story, "knowledge_leak", seed)

        assert context is not None
        assert story.scene(context) >= story.scene(target) + 2


def test_a_contradiction_rewrites_a_later_paragraph_against_the_opening() -> None:
    story = _story()
    for seed in range(20):
        [target], context = targets(story, "contradiction", seed)

        assert context is not None
        assert story.scene(context) == 1
        assert story.scene(target) >= 3


def test_flowery_damage_rewrites_three_long_paragraphs_of_one_middle_scene() -> None:
    story = _story(per_scene=5, short=1)
    for seed in range(20):
        numbers, context = targets(story, "flowery", seed)

        assert len(numbers) == 3
        assert len({story.scene(number) for number in numbers}) == 1
        assert story.scene(numbers[0]) not in {1, 5}
        assert all(len(story.paragraph(number).split()) >= 15 for number in numbers)
        assert context is None


def test_a_fault_is_never_planted_in_a_one_line_paragraph() -> None:
    story = _story(per_scene=3, short=2)
    for kind in ("unintroduced_character", "impossible_timing", "contradiction", "knowledge_leak"):
        for seed in range(20):
            [target], context = targets(story, kind, seed)

            assert story.paragraph(target).endswith("word")
            assert context is None or story.paragraph(context).endswith("word")


def test_an_unmotivated_turn_lands_in_the_last_scene() -> None:
    [target], _ = targets(_story(per_scene=3, short=1), "unmotivated_turn", 3)

    assert target == 14


DAMAGE_PHRASE = "Rewrite paragraph"


def _fake(replacement: Callable[[str], str]) -> Callable[[Json], Reply]:
    continuity = fake_continuity()

    def reply(body: Json) -> Reply:
        message = last_user_message(body)
        if DAMAGE_PHRASE in message:
            passage = message.split(DAMAGE_PHRASE)[1].split("\n\n")[1]
            return completion(json.dumps({"replacement": replacement(passage)}))
        if "list its coherence problems" in message:
            first = message.split("Story 1:\n\n")[1].split("Story 2:")[0]
            second = message.split("Story 2:\n\n")[1]
            problem = [{"quote": "BROKEN", "problem": "It breaks.", "severity": 3}]
            broken = ["BROKEN" in first, "BROKEN" in second]
            return completion(
                json.dumps(
                    {
                        "story_1_problems": problem if broken[0] else [],
                        "story_2_problems": problem if broken[1] else [],
                        "preferred": 0 if broken[0] == broken[1] else (2 if broken[0] else 1),
                        "strength": 2,
                        "reason": "One story breaks.",
                    }
                )
            )
        if "Decide which one is more" in message:
            first = message.split("Story 1:\n\n")[1]
            return completion(
                json.dumps(
                    {
                        "preferred": 2 if "BROKEN" in first.split("Story 2:")[0] else 1,
                        "strength": 2,
                        "reason": "One story breaks.",
                    }
                )
            )
        return continuity(body)

    return reply


@pytest.fixture
def damage_llm(fake_llm: FakeOpenAI, monkeypatch: pytest.MonkeyPatch) -> FakeOpenAI:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    fake_llm.default = _fake(lambda passage: "BROKEN " + passage)
    return fake_llm


def _damage_config(fake: FakeOpenAI, *kinds: str) -> dict[str, Any]:
    conditions: list[dict[str, Any]] = [CONTINUITY | {"params": {"repair_tries": 0}}]
    conditions += [
        {
            "name": f"damaged-{kind}",
            "pipeline": "planted_damage",
            "params": {"repair_tries": 0, "damage": kind},
        }
        for kind in kinds
    ]
    config = story_config(fake.base_url, conditions, briefs={"split": "dev", "ids": [BRIEF]})
    config["roles"]["critic"] = {"provider": "fake", "model": "fake-model", "params": {}}
    for binding in config["roles"].values():
        binding["family"] = "fake"
    return config


def _folders(run_dir: Path) -> dict[str, Path]:
    return {record["condition"]: run_dir / record["path"] for record in stories(run_dir)}


def _paragraphs(folder: Path) -> list[str]:
    return (folder / "story.md").read_text(encoding="utf-8").strip().split("\n\n")


def test_planted_damage_changes_one_paragraph_of_the_same_finished_story(
    damage_llm: FakeOpenAI, tmp_path: Path
) -> None:
    run_dir = run(tmp_path, _damage_config(damage_llm, "impossible_timing"))

    folders = _folders(run_dir)
    intact, damaged = (
        _paragraphs(folders["continuity"]),
        _paragraphs(folders["damaged-impossible_timing"]),
    )
    changed = [n for n, (a, b) in enumerate(zip(intact, damaged, strict=True), 1) if a != b]
    record = json.loads((folders["damaged-impossible_timing"] / "damage.json").read_text("utf-8"))
    assert [change["paragraph"] for change in record["changes"]] == changed
    assert len(changed) == 1
    assert damaged[changed[0] - 1] == "BROKEN " + intact[changed[0] - 1]
    planner = [r for r in damage_llm.requests if "story planner" in str(r.body["messages"][0])]
    assert len(planner) == 1


def test_scene_order_damage_needs_no_model_call(damage_llm: FakeOpenAI, tmp_path: Path) -> None:
    run_dir = run(tmp_path, _damage_config(damage_llm, "scene_order"))

    folder = _folders(run_dir)["damaged-scene_order"]
    record = json.loads((folder / "damage.json").read_text("utf-8"))
    assert len(record["swapped_scenes"]) == 2
    assert not [r for r in damage_llm.requests if DAMAGE_PHRASE in last_user_message(r.body)]
    assert sorted(_paragraphs(folder)) == sorted(_paragraphs(_folders(run_dir)["continuity"]))


def test_a_rewrite_that_changes_nothing_fails_the_story(
    damage_llm: FakeOpenAI, tmp_path: Path
) -> None:
    damage_llm.default = _fake(lambda passage: passage)

    run_dir = run(tmp_path, _damage_config(damage_llm, "contradiction"))

    statuses = {record["condition"]: record["status"] for record in stories(run_dir)}
    assert statuses["continuity"] == "ok"
    assert statuses["damaged-contradiction"] != "ok"


def _problems_config(fake: FakeOpenAI, batches: Path, name: str) -> dict[str, Any]:
    config = _judges_config(fake, batches, name)
    config["judges"]["pairwise_prompt"] = {"template": "judge_coherence", "version": 2}
    config["judges"]["pairwise_answer"] = "problems"
    return config


def _judges_config(fake: FakeOpenAI, batches: Path, name: str) -> dict[str, Any]:
    config = story_config(fake.base_url, [])
    del config["stories"]
    config["providers"]["other"] = dict(config["providers"]["fake"])
    config["prices"]["other/judge-b"] = {"input_per_mtok": 0.1, "output_per_mtok": 0.2}
    config["judges"] = {
        "batch": name,
        "batches_dir": str(batches),
        "modes": ["pairwise"],
        "pairwise_prompt": {"template": "judge_coherence", "version": 1},
        "allow_generator_families": True,
        "panel": [
            {"provider": "fake", "model": "fake-model", "family": "fake", "params": {}},
            {"provider": "other", "model": "judge-b", "family": "other", "params": {}},
        ],
    }
    return config


def test_the_damage_check_scores_the_panel_on_pairs_with_a_known_answer(
    damage_llm: FakeOpenAI, tmp_path: Path
) -> None:
    run_dir = run(tmp_path, _damage_config(damage_llm, "impossible_timing", "flowery"))
    batches = tmp_path / "batches"
    assert (
        main(
            [
                "review",
                "damage-batch",
                str(run_dir),
                "--name",
                "damage",
                "--damaged",
                "damaged-impossible_timing",
                "damaged-flowery",
                "--seed",
                "4",
                "--batches-dir",
                str(batches),
            ]
        )
        == 0
    )
    assert len(read_view(batches / "damage").pairs) == 2
    run(tmp_path, _judges_config(damage_llm, batches, "damage"))

    code = main(["review", "damage-report", "damage", "--batches-dir", str(batches)])

    result = json.loads((batches / "damage" / "damage-review-result.json").read_text("utf-8"))
    assert code == 0
    assert result["passed"] is True
    assert result["panel"] == {"hits": 2, "total": 2}
    assert set(result["by_kind"]) == {"damaged-impossible_timing", "damaged-flowery"}


def test_agreement_compares_the_panel_with_the_owners_coherence_scores(
    damage_llm: FakeOpenAI, tmp_path: Path
) -> None:
    run_dir = run(tmp_path, _damage_config(damage_llm, "impossible_timing"))
    batches = tmp_path / "batches"
    assert (
        main(
            [
                "eval",
                "batch",
                "owner",
                "--from",
                str(run_dir),
                "continuity",
                "--from",
                str(run_dir),
                "damaged-impossible_timing",
                "--seed",
                "2",
                "--rubric-dir",
                str(REPO / "benchmark" / "rubric"),
                "--batches-dir",
                str(batches),
            ]
        )
        == 0
    )
    view = read_view(batches / "owner")
    broken = "A" if "BROKEN" in view.pairs[0].a else "B"
    scores = {broken: 2, ("B" if broken == "A" else "A"): 4}
    record_judgement(
        batches / "owner",
        Judgement(
            pair=1,
            preferred="A",
            strength=1,
            at="2026-11-29T00:00:00+00:00",
            a=StoryScores(scores={"coherence": scores["A"]}),
            b=StoryScores(scores={"coherence": scores["B"]}),
        ),
    )
    (batches / "owner" / "closed.json").write_text(
        '{"closed_at": "2026-11-29T00:00:00+00:00", "judged": 1}\n', encoding="utf-8"
    )
    run(tmp_path, _judges_config(damage_llm, batches, "owner"))

    assert main(["review", "agreement", "owner", "--batches-dir", str(batches)]) == 0

    result = json.loads((batches / "owner" / "agreement-review-result.json").read_text("utf-8"))
    assert result["panel"] == {"hits": 1, "total": 1}


def test_a_report_can_count_only_the_judges_it_names(
    damage_llm: FakeOpenAI, tmp_path: Path
) -> None:
    run_dir = run(tmp_path, _damage_config(damage_llm, "impossible_timing"))
    batches = tmp_path / "batches"
    build = ["review", "damage-batch", str(run_dir), "--name", "damage", "--seed", "4"]
    build += ["--damaged", "damaged-impossible_timing", "--batches-dir", str(batches)]
    assert main(build) == 0
    run(tmp_path, _judges_config(damage_llm, batches, "damage"))
    report = ["review", "damage-report", "damage", "--batches-dir", str(batches)]

    assert main([*report, "--judge", "other/judge-b"]) == 0
    result = json.loads((batches / "damage" / "damage-review-result.json").read_text("utf-8"))
    assert result["judges"] == ["other/judge-b"]
    assert main([*report, "--judge", "openai/absent"]) == 2


def test_compare_counts_each_versions_judged_wins_and_ties(
    damage_llm: FakeOpenAI, tmp_path: Path
) -> None:
    run_dir = run(tmp_path, _damage_config(damage_llm, "impossible_timing"))
    batches = tmp_path / "batches"
    build = ["eval", "batch", "pair", "--seed", "2", "--batches-dir", str(batches)]
    build += ["--from", str(run_dir), "continuity", "--from", str(run_dir)]
    build += ["damaged-impossible_timing", "--rubric-dir", str(REPO / "benchmark" / "rubric")]
    assert main(build) == 0
    run(tmp_path, _judges_config(damage_llm, batches, "pair"))

    assert main(["review", "compare", "pair", "--batches-dir", str(batches)]) == 0

    result = json.loads((batches / "pair" / "compare-review-result.json").read_text("utf-8"))
    assert result["wins"] == {"continuity": 1, "damaged-impossible_timing": 0}
    assert result["ties"] == 0
    assert result["pairs"] == [{"pair": 1, "brief": BRIEF, "winner": "continuity"}]


def _records(batch: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for path in sorted((batch / "judges").glob("*.jsonl"))
        for line in path.read_text("utf-8").splitlines()
    ]


def test_a_problem_list_judge_records_each_storys_problems(
    damage_llm: FakeOpenAI, tmp_path: Path
) -> None:
    run_dir = run(tmp_path, _damage_config(damage_llm, "impossible_timing"))
    batches = tmp_path / "batches"
    build = ["review", "damage-batch", str(run_dir), "--name", "damage", "--seed", "4"]
    build += ["--damaged", "damaged-impossible_timing", "--batches-dir", str(batches)]
    assert main(build) == 0
    run(tmp_path, _problems_config(damage_llm, batches, "damage"))

    records = _records(batches / "damage")
    assert {record["equal"] for record in records} == {False}
    for record in records:
        broken = "B" if record["preferred"] == "A" else "A"
        assert record["problems"] == {broken: 1, record["preferred"]: 0}
    assert main(["review", "damage-report", "damage", "--batches-dir", str(batches)]) == 0


def test_a_judge_finding_no_difference_in_both_orders_is_consistent_but_a_tie() -> None:
    def equal(judge: str, order: Order) -> JudgeRecord:
        return JudgeRecord(
            judge=judge, family=judge, mode="pairwise", pair=1, order=order, equal=True
        )

    latest = _latest(equal("x", "AB"), equal("x", "BA"))

    assert consistent(latest, "x", 1)
    assert judge_preference(latest, "x", 1) is None
    assert panel_preference(latest, ["x"], 1) is None


def test_equal_in_one_order_and_a_choice_in_the_other_is_inconsistent() -> None:
    latest = _latest(
        _record("x", 1, "AB", "A"),
        JudgeRecord(judge="x", family="x", mode="pairwise", pair=1, order="BA", equal=True),
    )

    assert not consistent(latest, "x", 1)
    assert judge_preference(latest, "x", 1) is None


def test_equal_pairs_count_as_ties_in_a_comparison(damage_llm: FakeOpenAI, tmp_path: Path) -> None:
    run_dir = run(tmp_path, _damage_config(damage_llm, "scene_order"))
    batches = tmp_path / "batches"
    build = ["eval", "batch", "pair", "--seed", "2", "--batches-dir", str(batches)]
    build += ["--from", str(run_dir), "continuity", "--from", str(run_dir)]
    build += ["damaged-scene_order", "--rubric-dir", str(REPO / "benchmark" / "rubric")]
    assert main(build) == 0
    run(tmp_path, _problems_config(damage_llm, batches, "pair"))

    assert main(["review", "compare", "pair", "--batches-dir", str(batches)]) == 0

    result = json.loads((batches / "pair" / "compare-review-result.json").read_text("utf-8"))
    assert result["ties"] == 1
    assert {record["equal"] for record in _records(batches / "pair")} == {True}
