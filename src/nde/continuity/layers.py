"""The layered plan: the proposal's narrative layers on top of a continuity plan.

The continuity plan says what happens, who is in it and how long it takes. The
layers add what changes beneath the events, scene by scene: tension, what the
reader should feel, what characters openly and secretly want, how relationships
shift, who learns what, what is left unsaid, motifs, and setups with their
payoffs. They mirror the channels of the reviewed narrative schema in a compact
form a prose writer can follow.

The writer gets the layers as plain sentences, never as JSON, and is told to
show them through action and speech rather than name them.
"""

from collections.abc import Callable
from typing import Any, Self, cast, override

from pydantic import Field, create_model, model_validator

from nde.continuity.plan import (
    APPEARANCE_RULE,
    KNOWLEDGE_RULE,
    PLAIN_STYLE_RULES,
    ContinuityPlan,
    clock_note,
    render_plan,
    render_sheets,
)
from nde.llm.config import Strict
from nde.prose.scenes import SceneSpec

READER = "reader"
MAX_TENSION = 4

SHOW_RULE = (
    "Show these layers through what people do and say. Never name the theme, a feeling, "
    "a tension level, a motif or a setup in the prose."
)


class Intention(Strict):
    character: str = Field(min_length=1, description="a character on the sheets")
    openly_wants: str = Field(
        min_length=1, description="what they are seen to want or do in the scene"
    )
    privately_wants: str | None = Field(
        default=None,
        description="what they privately want or hide in the scene; null if nothing",
    )


class RelationshipChange(Strict):
    between: list[str] = Field(
        min_length=2, max_length=2, description="the two characters, by their sheet names"
    )
    change: str = Field(
        min_length=1, description="how trust, warmth, power or dependence shifts, and why"
    )


class Reveal(Strict):
    learner: str = Field(
        min_length=1,
        description='who learns it: a character on the sheets, or "reader" for the reader only',
    )
    fact: str = Field(min_length=1, description="what they learn, in one sentence")
    how: str = Field(min_length=1, description="how they learn it on the page")


class SceneLayers(Strict):
    tension_start: int = Field(ge=0, le=MAX_TENSION, description="0 calm to 4 extreme")
    tension_end: int = Field(ge=0, le=MAX_TENSION, description="0 calm to 4 extreme")
    tension_note: str = Field(
        min_length=1, description="what raises, holds or releases the tension"
    )
    reader_feeling: str = Field(
        min_length=1, description='what the reader should feel, as "from X to Y"'
    )
    intentions: list[Intention] = Field(
        description="each character in the scene whose wants matter here"
    )
    relationship_changes: list[RelationshipChange] = Field(
        description="relationships that shift in this scene; empty if none"
    )
    reveals: list[Reveal] = Field(
        description="facts a character or the reader learns in this scene; empty if none"
    )
    subtext: str | None = Field(
        default=None, description="what is meant but left unsaid; null if nothing"
    )
    motifs: list[str] = Field(description="names of the story's motifs that appear in this scene")


class Motif(Strict):
    name: str = Field(min_length=1, description="a short name, such as an object or image")
    meaning: str = Field(min_length=1, description="what it comes to stand for")


class Setup(Strict):
    planted: str = Field(min_length=1, description="the detail or promise the reader is given")
    planted_in_scene: int = Field(ge=1)
    payoff: str = Field(min_length=1, description="how it pays off later")
    paid_off_in_scene: int = Field(ge=1)


class StoryLayers(Strict):
    theme: str = Field(min_length=1, description="the question the story keeps asking")
    reader_journey: str = Field(
        min_length=1, description="the reader's emotional path from the first scene to the last"
    )
    motifs: list[Motif] = Field(max_length=3, description="up to three recurring motifs")
    setups: list[Setup] = Field(
        min_length=1, max_length=4, description="one to four setups that pay off later"
    )
    scenes: list[SceneLayers] = Field(description="one entry per planned scene, in order")


def problems(plan: ContinuityPlan, layers: StoryLayers) -> list[str]:
    """Everything in `layers` that does not fit the plan it was made for."""
    found: list[str] = []
    count = len(plan.scenes)
    if len(layers.scenes) != count:
        found.append(f"give layers for exactly {count} scenes, not {len(layers.scenes)}")
    motifs = {motif.name.casefold() for motif in layers.motifs}

    def person(name: str, scene: int, what: str) -> None:
        sheet = plan.sheet_for(name)
        if sheet is None:
            found.append(f"scene {scene} {what} {name!r}, who has no character sheet")
        elif sheet.enters_scene > scene:
            found.append(
                f"scene {scene} {what} {sheet.name}, who does not enter until scene "
                f"{sheet.enters_scene}"
            )

    for number, scene in enumerate(layers.scenes, 1):
        for intention in scene.intentions:
            person(intention.character, number, "gives intentions for")
        for change in scene.relationship_changes:
            for name in change.between:
                person(name, number, "changes a relationship of")
        for reveal in scene.reveals:
            if reveal.learner.casefold() != READER:
                person(reveal.learner, number, "has a reveal for")
        found += [
            f"scene {number} uses the motif {name!r}, which is not one of the story's motifs"
            for name in scene.motifs
            if name.casefold() not in motifs
        ]
    for number, setup in enumerate(layers.setups, 1):
        if not setup.planted_in_scene < setup.paid_off_in_scene <= count:
            found.append(
                f"setup {number} must be planted before it pays off, within scenes 1 to "
                f"{count}: planted in {setup.planted_in_scene}, paid off in "
                f"{setup.paid_off_in_scene}"
            )
    return found


def layers_model(plan: ContinuityPlan) -> type[StoryLayers]:
    """`StoryLayers`, rejecting layers that do not fit `plan`, so they go back for repair."""

    def check(layers: StoryLayers) -> StoryLayers:
        found = problems(plan, layers)
        if found:
            raise ValueError("; ".join(found))
        return layers

    validator = cast("Callable[..., Any]", model_validator(mode="after")(check))
    return create_model("StoryLayers", __base__=StoryLayers, __validators__={"_fits": validator})


class LayeredPlan(ContinuityPlan):
    """A continuity plan with its layers, numbered for the checks to cite."""

    layers: StoryLayers

    @model_validator(mode="after")
    def _layers_fit(self) -> Self:
        found = problems(self, self.layers)
        if found:
            raise ValueError("; ".join(found))
        return self

    @classmethod
    def join(cls, plan: ContinuityPlan, layers: StoryLayers) -> "LayeredPlan":
        return cls.model_validate(
            plan.model_dump(mode="json") | {"layers": layers.model_dump(mode="json")}
        )

    def labelled_items(self) -> dict[str, tuple[int, Reveal | RelationshipChange]]:
        """Every reveal (R1...) and relationship change (C1...), with its scene number."""
        reveals = [
            (number, reveal)
            for number, scene in enumerate(self.layers.scenes, 1)
            for reveal in scene.reveals
        ]
        changes = [
            (number, change)
            for number, scene in enumerate(self.layers.scenes, 1)
            for change in scene.relationship_changes
        ]
        labelled: dict[str, tuple[int, Reveal | RelationshipChange]] = {}
        for index, item in enumerate(reveals, 1):
            labelled[f"R{index}"] = item
        for index, item in enumerate(changes, 1):
            labelled[f"C{index}"] = item
        return labelled

    def labelled_setups(self) -> dict[str, Setup]:
        return {f"S{number}": setup for number, setup in enumerate(self.layers.setups, 1)}

    @override
    def describe(self) -> str:
        return f"{render_plan(self)}\n\n{render_layers(self)}"


def _learner(reveal: Reveal) -> str:
    return "The reader" if reveal.learner.casefold() == READER else reveal.learner


def _render_item(label: str, item: Reveal | RelationshipChange) -> str:
    if isinstance(item, Reveal):
        return f"{label}: {_learner(item)} learns that {item.fact} How: {item.how}"
    return f"{label}: between {item.between[0]} and {item.between[1]}, {item.change}"


def render_story_shape(layers: StoryLayers) -> str:
    lines = [
        f"The story's question: {layers.theme}",
        f"The reader's journey: {layers.reader_journey}",
    ]
    lines += [f"Motif, {motif.name}: {motif.meaning}" for motif in layers.motifs]
    return "\n".join(lines)


def render_layers(plan: LayeredPlan) -> str:
    """The layers with their labels, for the steps that work on a finished story."""
    items = plan.labelled_items()
    lines = ["Layers:", "", render_story_shape(plan.layers), "", "Setups:"]
    lines += [
        f"{label}: {setup.planted} (planted in scene {setup.planted_in_scene}); pays off in "
        f"scene {setup.paid_off_in_scene}: {setup.payoff}"
        for label, setup in plan.labelled_setups().items()
    ]
    for number, scene in enumerate(plan.layers.scenes, 1):
        lines += [
            "",
            f"Scene {number}: tension {scene.tension_start} to {scene.tension_end} of "
            f"{MAX_TENSION} ({scene.tension_note}); the reader feels {scene.reader_feeling}",
        ]
        lines += [_render_item(label, item) for label, (at, item) in items.items() if at == number]
    return "\n".join(lines)


def _scene_lines(plan: LayeredPlan, number: int) -> list[str]:
    scene = plan.layers.scenes[number - 1]
    lines = [
        f"- Tension: from {scene.tension_start} to {scene.tension_end} of {MAX_TENSION}. "
        f"{scene.tension_note}",
        f"- The reader should feel: {scene.reader_feeling}",
    ]
    for intention in scene.intentions:
        line = f"- {intention.character} openly wants {intention.openly_wants}"
        if intention.privately_wants:
            line += f"; privately, {intention.privately_wants}"
        lines.append(line)
    lines += [
        f"- Between {change.between[0]} and {change.between[1]}: {change.change}"
        for change in scene.relationship_changes
    ]
    lines += [
        f"- {_learner(reveal)} learns that {reveal.fact} How: {reveal.how}"
        for reveal in scene.reveals
    ]
    if scene.subtext:
        lines.append(f"- Left unsaid: {scene.subtext}")
    for setup in plan.layers.setups:
        if setup.planted_in_scene == number:
            lines.append(
                f"- Plant this, without drawing attention to it: {setup.planted} "
                f"(it pays off in scene {setup.paid_off_in_scene})"
            )
        if setup.paid_off_in_scene == number:
            lines.append(
                f"- Pay this off: {setup.payoff} (it was planted in scene "
                f"{setup.planted_in_scene}: {setup.planted})"
            )
    lines += [f"- Let the motif appear: {name}" for name in scene.motifs]
    return lines


def layered_scene_specs(plan: LayeredPlan) -> list[SceneSpec]:
    """The planned scenes with the sheets, rules and that scene's layers as plain notes."""
    shared = (
        f"Character sheets:\n\n{render_sheets(plan)}\n\n{KNOWLEDGE_RULE}\n\n{APPEARANCE_RULE}\n\n"
        f"{PLAIN_STYLE_RULES}"
    )
    shape = render_story_shape(plan.layers)
    specs: list[SceneSpec] = []
    for number, scene in enumerate(plan.scenes, 1):
        layered = "\n".join(
            [
                "Beneath the events, this scene must do the following.",
                *_scene_lines(plan, number),
                SHOW_RULE,
            ]
        )
        notes = f"{clock_note(scene)}\n\n{shape}\n\n{layered}\n\n{shared}"
        specs.append(SceneSpec(summary=scene.summary, beats=scene.beats, notes=notes))
    return specs
