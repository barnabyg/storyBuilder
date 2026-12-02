"""A skeleton: a new story's structure, proposed before any content and checked in code.

The planner proposes scenes with a function, a share of the story's length, tension at
start and end, what each plants, pays off or reveals, and which scene holds the main
reversal and the climax. Content stays out: the skeleton says "a detail that later
saves the protagonist", not what the detail is. Code then measures the skeleton the
same way it measured the well-regarded stories, and sends it back for repair until it
falls within the rulebook's checked ranges and common features.
"""

from collections.abc import Callable
from itertools import accumulate
from typing import Any, Literal, Self, cast

from pydantic import Field, create_model, model_validator

from nde.llm.config import Strict
from nde.patterns.rules import FEATURE_SHARE, FIFTH, Rulebook
from nde.patterns.structure import MAX_TENSION, Ending, Function, Viewpoint

# Scenes are coarser than paragraphs, so positions get this much slack.
SLACK = 0.05
SHARE_TOLERANCE = 0.02


class SkeletonReveal(Strict):
    what: str = Field(min_length=1, description="what comes out, without story content")
    learner: str = Field(min_length=1, description='"reader", or a role such as "protagonist"')
    withheld: bool = Field(description="whether the story has held it back until now")
    major: bool = Field(description="whether it changes how the story is understood")


class SkeletonScene(Strict):
    function: Function
    share: float = Field(gt=0, lt=1, description="this scene's share of the story's length")
    tension_start: int = Field(ge=0, le=MAX_TENSION)
    tension_end: int = Field(ge=0, le=MAX_TENSION)
    purpose: str = Field(min_length=1, description="what the scene must do, without content")
    enters: list[str] = Field(description="roles that first appear here, such as 'protagonist'")
    reveals: list[SkeletonReveal] = Field(description="what comes out in this scene")


class SkeletonSetup(Strict):
    label: str = Field(min_length=1, description="S1, S2 and so on")
    what: str = Field(min_length=1, description="the kind of detail, without story content")
    plant_scene: int = Field(ge=1)
    payoff_scene: int = Field(ge=1)
    payoff: Literal["fulfilled", "reversed", "ironic"]


class Skeleton(Strict):
    question: str = Field(min_length=1, description="the shape of the central question")
    viewpoint: Viewpoint
    ending: Ending
    reversal_scene: int | None = Field(description="the scene of the main reversal, or null")
    climax_scene: int = Field(ge=1)
    scenes: list[SkeletonScene] = Field(min_length=1)
    setups: list[SkeletonSetup]

    @model_validator(mode="after")
    def _scenes_exist(self) -> Self:
        count = len(self.scenes)
        cited = [self.climax_scene]
        cited += [] if self.reversal_scene is None else [self.reversal_scene]
        for setup in self.setups:
            cited += [setup.plant_scene, setup.payoff_scene]
            if setup.payoff_scene <= setup.plant_scene:
                raise ValueError(f"{setup.label} must pay off after the scene it is planted in")
        bad = sorted({n for n in cited if not 1 <= n <= count})
        if bad:
            raise ValueError(f"scenes {bad} do not exist; the skeleton has 1 to {count}")
        return self

    def starts(self) -> list[float]:
        return [0.0, *accumulate(scene.share for scene in self.scenes)][: len(self.scenes)]

    def middle(self, scene: int) -> float:
        return self.starts()[scene - 1] + self.scenes[scene - 1].share / 2


def measures(skeleton: Skeleton, words: int) -> dict[str, float | None]:
    """The skeleton's values for the rulebook's checked measures."""
    scenes = skeleton.scenes
    starts = skeleton.starts()
    peak = max(scene.tension_end for scene in scenes)
    peak_index = max(i for i, scene in enumerate(scenes) if scene.tension_end == peak)
    releases = 0
    previous: int | None = None
    for scene in scenes[:peak_index]:
        if scene.tension_end < scene.tension_start or (
            previous is not None and scene.tension_start < previous
        ):
            releases += 1
        previous = scene.tension_end
    entries = [starts[i] for i, scene in enumerate(scenes) if scene.enters]
    distances = sorted(
        skeleton.middle(s.payoff_scene) - skeleton.middle(s.plant_scene) for s in skeleton.setups
    )
    return {
        "first_turn": next(
            (starts[i] for i, s in enumerate(scenes) if s.function != "setup"), None
        ),
        "reversal": None
        if skeleton.reversal_scene is None
        else skeleton.middle(skeleton.reversal_scene),
        "climax": skeleton.middle(skeleton.climax_scene),
        "peak": skeleton.middle(peak_index + 1),
        "releases_before_peak": float(releases),
        "last_entry": max(entries, default=0.0),
        "setup_distance": distances[len(distances) // 2] if distances else None,
        "setups_per_1000_words": 1000 * len(skeleton.setups) / words,
        "final_tension": float(scenes[-1].tension_end),
    }


def _feature(rulebook: Rulebook, rule_id: str) -> bool:
    rule = next((r for r in rulebook.rules if r.id == rule_id), None)
    return rule is not None and rule.follow >= FEATURE_SHARE * rule.of


def _range_problems(skeleton: Skeleton, rulebook: Rulebook, words: int) -> list[str]:
    found: list[str] = []
    values = measures(skeleton, words)
    for rule in rulebook.checked():
        value = values.get(rule.id)
        if rule.low is None or rule.high is None:
            continue
        if value is None:
            if rule.id != "reversal":
                found.append(f"{rule.statement} The skeleton has none.")
            continue
        whole = rule.id in {"releases_before_peak", "final_tension"}
        rate = rule.id.endswith("_per_1000_words")
        slack = 0 if whole or rate else SLACK
        if not rule.low - slack <= value <= rule.high + slack:
            shown = f"{value:g}" if whole else f"{value:.1f}" if rate else f"{value:.0%}"
            found.append(f"{rule.statement} This skeleton gives {shown}.")
    return found


def _feature_problems(skeleton: Skeleton, rulebook: Rulebook) -> list[str]:
    scenes = skeleton.scenes
    reveals = [(i + 1, r) for i, s in enumerate(scenes) for r in s.reveals]
    checks: list[tuple[str, bool, str]] = [
        (
            "has_reversal",
            skeleton.reversal_scene is not None,
            "Most of the stories have a main reversal; give the skeleton one.",
        ),
        (
            "withheld",
            any(r.withheld for _, r in reveals),
            "Most of the stories hold back at least one fact; hold one back.",
        ),
        (
            "late_major_reveal",
            any(r.major and skeleton.middle(n) >= 1 - FIFTH for n, r in reveals),
            "Most of the stories have a major reveal in the last fifth; add one.",
        ),
        (
            "calm_opening",
            scenes[0].tension_start <= 1,
            "Most of the stories open calm, at tension 0 or 1.",
        ),
        (
            "short_aftermath",
            1 - skeleton.middle(skeleton.climax_scene) <= FIFTH,
            "In most of the stories no more than a fifth follows the climax.",
        ),
        (
            "opens_with_setup",
            scenes[0].function == "setup",
            "Most of the stories open with a setup scene.",
        ),
    ]
    return [message for rule_id, ok, message in checks if _feature(rulebook, rule_id) and not ok]


def problems(
    skeleton: Skeleton, rulebook: Rulebook, scene_range: tuple[int, int], words: int
) -> list[str]:
    """Every way the skeleton strays from the rulebook or the brief's scene range."""
    found: list[str] = []
    low, high = scene_range
    if not low <= len(skeleton.scenes) <= high:
        found.append(f"use {low} to {high} scenes, not {len(skeleton.scenes)}")
    total = sum(scene.share for scene in skeleton.scenes)
    if abs(total - 1) > SHARE_TOLERANCE:
        found.append(f"the scene shares must add up to 1, not {total:.2f}")
    return (
        found + _range_problems(skeleton, rulebook, words) + _feature_problems(skeleton, rulebook)
    )


def skeleton_model(rulebook: Rulebook, scene_range: tuple[int, int], words: int) -> type[Skeleton]:
    """`Skeleton`, sent back for repair until it fits the rulebook and the brief."""

    def check(skeleton: Skeleton) -> Skeleton:
        found = problems(skeleton, rulebook, scene_range, words)
        if found:
            raise ValueError("; ".join(found))
        return skeleton

    validator = cast("Callable[..., Any]", model_validator(mode="after")(check))
    return create_model("Skeleton", __base__=Skeleton, __validators__={"_fits": validator})


def render(skeleton: Skeleton) -> str:
    """The skeleton in plain lines, for the step that fills it and for the record."""
    starts = skeleton.starts()
    lines = [
        f"Central question: {skeleton.question}",
        f"Viewpoint: {skeleton.viewpoint.replace('_', ' ')}. "
        f"Ending: {skeleton.ending.replace('_', ' ')}.",
    ]
    for number, scene in enumerate(skeleton.scenes, 1):
        marks: list[str] = []
        if number == skeleton.reversal_scene:
            marks.append("main reversal")
        if number == skeleton.climax_scene:
            marks.append("climax")
        mark = f" [{', '.join(marks)}]" if marks else ""
        lines.append(
            f"Scene {number}{mark}: {scene.function.replace('_', ' ')}, "
            f"from {starts[number - 1]:.0%} for {scene.share:.0%} of the story, "
            f"tension {scene.tension_start} to "
            f"{scene.tension_end}. {scene.purpose}"
        )
        if scene.enters:
            lines.append(f"  Enters: {', '.join(scene.enters)}")
        lines += [
            f"  Reveal to {r.learner}: {r.what}{' (held back until now)' if r.withheld else ''}"
            for r in scene.reveals
        ]
        for setup in skeleton.setups:
            if setup.plant_scene == number:
                lines.append(
                    f"  Plant {setup.label}: {setup.what} (pays off in scene {setup.payoff_scene})"
                )
            if setup.payoff_scene == number:
                lines.append(f"  Pay off {setup.label}: {setup.what} ({setup.payoff})")
    return "\n".join(lines)
