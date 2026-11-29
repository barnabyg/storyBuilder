"""The layer check: does each scene deliver the movement its layers planned?

A model reads the story and reports, scene by scene, how tense it reads at the
start and end, and where each planned reveal, relationship change, setup and
payoff appears, citing paragraphs. Plain code compares that with the plan.
Like the other checks it guides repair and never rates the story.
"""

from collections.abc import Iterable
from typing import override

from pydantic import Field

from nde.continuity.audit import AuditRecord
from nde.continuity.flags import Flag
from nde.continuity.layers import MAX_TENSION, LayeredPlan, Reveal
from nde.continuity.plan import ContinuityPlan
from nde.continuity.story import NumberedStory
from nde.llm.config import Strict

TENSION = "missed_tension"
LAYER = "missed_layer"
SETUP = "missing_setup"
PAYOFF = "missing_payoff"
# A planned flat scene may drift by one step either way before it is flagged.
FLAT_SLACK = 1


class SceneReading(Strict):
    scene: int = Field(ge=1, description="the scene number")
    tension_start: int = Field(ge=0, le=MAX_TENSION, description="as it reads: 0 calm, 4 extreme")
    tension_end: int = Field(ge=0, le=MAX_TENSION, description="as it reads: 0 calm, 4 extreme")
    why: str = Field(min_length=1, description="one sentence on what makes it read that way")


class ItemReading(Strict):
    label: str = Field(min_length=1, description="the planned item's label, such as R1 or C2")
    paragraph: int | None = Field(
        default=None, description="the paragraph that shows it; null if the story never does"
    )
    why: str = Field(min_length=1, description="one sentence on what the story shows")


class SetupReading(Strict):
    label: str = Field(min_length=1, description="the setup's label, such as S1")
    planted_paragraph: int | None = Field(
        default=None, description="the paragraph that plants it; null if never planted"
    )
    payoff_paragraph: int | None = Field(
        default=None, description="the paragraph that pays it off; null if it never pays off"
    )
    why: str = Field(min_length=1, description="one sentence on what the story shows")


class LayerAudit(AuditRecord):
    scenes: list[SceneReading] = Field(description="one reading per scene, in order")
    items: list[ItemReading] = Field(description="one reading per planned R and C item")
    setups: list[SetupReading] = Field(description="one reading per planned setup")

    @override
    def cited_paragraphs(self) -> Iterable[int]:
        for item in self.items:
            if item.paragraph is not None:
                yield item.paragraph
        for setup in self.setups:
            yield from (
                number
                for number in (setup.planted_paragraph, setup.payoff_paragraph)
                if number is not None
            )


def _direction(start: int, end: int) -> int:
    return (end > start) - (end < start)


def _last_of_scene(story: NumberedStory, scene: int) -> int:
    numbers = [number for number in range(1, len(story) + 1) if story.scene(number) == scene]
    return numbers[-1] if numbers else story.first_of_scene(scene)


def _tension_flags(plan: LayeredPlan, story: NumberedStory, audit: LayerAudit) -> list[Flag]:
    flags: list[Flag] = []
    readings = {reading.scene: reading for reading in audit.scenes}
    for number, planned in enumerate(plan.layers.scenes, 1):
        reading = readings.get(number)
        if reading is None:
            continue
        want = _direction(planned.tension_start, planned.tension_end)
        got = _direction(reading.tension_start, reading.tension_end)
        drift = abs(reading.tension_end - reading.tension_start)
        missed = drift > FLAT_SLACK if want == 0 else got != want
        if missed:
            paragraph = _last_of_scene(story, number)
            flags.append(
                Flag(
                    problem_type=TENSION,
                    passage=story.paragraph(paragraph),
                    paragraph=paragraph,
                    reason=(
                        f"Scene {number} should take tension from {planned.tension_start} to "
                        f"{planned.tension_end} ({planned.tension_note}), but it reads "
                        f"{reading.tension_start} to {reading.tension_end}: {reading.why}"
                    ),
                )
            )
    return flags


def _item_flags(plan: LayeredPlan, story: NumberedStory, audit: LayerAudit) -> list[Flag]:
    flags: list[Flag] = []
    readings = {reading.label: reading for reading in audit.items}
    for label, (scene, item) in plan.labelled_items().items():
        reading = readings.get(label)
        paragraph = None if reading is None else reading.paragraph
        what = f"{label} ({item.fact if isinstance(item, Reveal) else item.change})"
        if paragraph is None:
            at = story.first_of_scene(scene)
            reason = f"Scene {scene} should show {what}, but the story never does."
        elif story.scene(paragraph) != scene:
            at = paragraph
            reason = (
                f"{what} is planned for scene {scene}, but the story shows it in scene "
                f"{story.scene(paragraph)}."
            )
        else:
            continue
        flags.append(
            Flag(problem_type=LAYER, passage=story.paragraph(at), paragraph=at, reason=reason)
        )
    return flags


def _setup_flags(plan: LayeredPlan, story: NumberedStory, audit: LayerAudit) -> list[Flag]:
    flags: list[Flag] = []
    readings = {reading.label: reading for reading in audit.setups}

    def flag(problem_type: str, paragraph: int, reason: str) -> None:
        flags.append(
            Flag(
                problem_type=problem_type,
                passage=story.paragraph(paragraph),
                paragraph=paragraph,
                reason=reason,
            )
        )

    for label, setup in plan.labelled_setups().items():
        reading = readings.get(label)
        planted = None if reading is None else reading.planted_paragraph
        payoff = None if reading is None else reading.payoff_paragraph
        if planted is None:
            flag(
                SETUP,
                story.first_of_scene(setup.planted_in_scene),
                f"{label}: scene {setup.planted_in_scene} should plant {setup.planted}, but the "
                "story never does.",
            )
        if payoff is None:
            flag(
                PAYOFF,
                story.first_of_scene(setup.paid_off_in_scene),
                f"{label}: scene {setup.paid_off_in_scene} should pay off {setup.planted} with "
                f"{setup.payoff}, but the story never does.",
            )
        elif planted is not None and payoff <= planted:
            flag(
                PAYOFF,
                payoff,
                f"{label}: the payoff, {setup.payoff}, comes before or with its setup, "
                f"{setup.planted}.",
            )
    return flags


def check_layers(plan: ContinuityPlan, story: NumberedStory, audit: LayerAudit) -> list[Flag]:
    if not isinstance(plan, LayeredPlan):
        raise TypeError("the layer check needs a layered plan")
    return [
        *_tension_flags(plan, story, audit),
        *_item_flags(plan, story, audit),
        *_setup_flags(plan, story, audit),
    ]
