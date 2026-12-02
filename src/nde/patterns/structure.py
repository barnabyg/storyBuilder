"""A structural definition: a story's skeleton, recorded apart from its words.

A model reads the story with numbered paragraphs and records its scenes and what each
does, how tense each scene is at its start and end, when characters enter, what is
revealed to whom, and which planted details pay off where. It cites paragraph
numbers, never quotations, so code can turn every citation into an exact position:
the share of the story's words that come before it.
"""

from collections.abc import Callable, Sequence
from itertools import pairwise
from typing import Any, Literal, Self, cast

from pydantic import Field, create_model, model_validator

from nde.llm.config import Strict

type Function = Literal[
    "setup",
    "inciting_incident",
    "complication",
    "escalation",
    "reversal",
    "revelation",
    "climax",
    "resolution",
    "coda",
]
type Ending = Literal["as_hoped", "against_hope", "ironic", "open", "twist"]
type Viewpoint = Literal["first_person", "close_third", "distant_third", "shifting"]
type TimeJump = Literal["none", "minutes", "hours", "days", "weeks_or_more"]
MAX_TENSION = 4


class Scene(Strict):
    first_paragraph: int = Field(ge=1, description="the paragraph the scene starts at")
    function: Function = Field(description="what the scene mainly does in the story")
    summary: str = Field(min_length=1, description="what happens, in one sentence")
    tension_start: int = Field(ge=0, le=MAX_TENSION, description="0 calm to 4 extreme")
    tension_end: int = Field(ge=0, le=MAX_TENSION, description="0 calm to 4 extreme")
    time_jump_before: TimeJump = Field(description="story time skipped before this scene")


class Character(Strict):
    name: str = Field(min_length=1)
    role: Literal["protagonist", "antagonist", "ally", "other"]
    first_paragraph: int = Field(ge=1, description="the paragraph they first appear in")


class Reveal(Strict):
    fact: str = Field(min_length=1, description="what is revealed, in one sentence")
    learner: str = Field(
        min_length=1, description='who learns it: "reader", or a character\'s name'
    )
    paragraph: int = Field(ge=1)
    withheld: bool = Field(description="whether the story deliberately held it back until now")
    major: bool = Field(description="whether it changes how the story is understood")


class Setup(Strict):
    detail: str = Field(min_length=1, description="the planted detail, in a few words")
    planted_paragraph: int = Field(ge=1)
    payoff_paragraph: int = Field(ge=1)
    payoff: Literal["fulfilled", "reversed", "ironic"]

    @model_validator(mode="after")
    def _planted_first(self) -> Self:
        if self.payoff_paragraph <= self.planted_paragraph:
            raise ValueError(f"{self.detail}: the payoff must come after it is planted")
        return self


class StructuralDefinition(Strict):
    central_question: str = Field(min_length=1, description="the question the story turns on")
    viewpoint: Viewpoint
    ending: Ending = Field(description="how the ending answers the central question")
    protagonist_changes: bool = Field(description="whether the protagonist is changed at the end")
    main_reversal_paragraph: int | None = Field(
        description="where the story's main reversal of fortune or understanding happens; "
        "null if it has none"
    )
    climax_paragraph: int = Field(ge=1, description="the paragraph of greatest intensity")
    scenes: list[Scene] = Field(min_length=1, description="every scene, in order")
    characters: list[Character] = Field(description="every character who acts or speaks")
    reveals: list[Reveal] = Field(description="every fact that matters, when it comes out")
    setups: list[Setup] = Field(description="details planted early that pay off later")

    @model_validator(mode="after")
    def _scenes_in_order(self) -> Self:
        starts = [scene.first_paragraph for scene in self.scenes]
        if starts[0] != 1:
            raise ValueError("the first scene must start at paragraph 1")
        if any(b <= a for a, b in pairwise(starts)):
            raise ValueError("scenes must start at increasing paragraphs")
        return self

    def cited(self) -> list[int]:
        cited = [scene.first_paragraph for scene in self.scenes]
        cited += [self.climax_paragraph]
        cited += [] if self.main_reversal_paragraph is None else [self.main_reversal_paragraph]
        cited += [character.first_paragraph for character in self.characters]
        cited += [reveal.paragraph for reveal in self.reveals]
        for setup in self.setups:
            cited += [setup.planted_paragraph, setup.payoff_paragraph]
        return cited


def bounded(paragraphs: int) -> type[StructuralDefinition]:
    """`StructuralDefinition`, rejecting citations of paragraphs the story does not have."""

    def check(definition: StructuralDefinition) -> StructuralDefinition:
        bad = sorted({n for n in definition.cited() if not 1 <= n <= paragraphs})
        if bad:
            raise ValueError(f"paragraphs {bad} do not exist; the story has 1 to {paragraphs}")
        return definition

    validator = cast("Callable[..., Any]", model_validator(mode="after")(check))
    return create_model(
        "StructuralDefinition",
        __base__=StructuralDefinition,
        __validators__={"_citations_exist": validator},
    )


def render_numbered(paragraphs: Sequence[str]) -> str:
    return "\n\n".join(f"[{number}] {text}" for number, text in enumerate(paragraphs, 1))


class Positions:
    """Paragraph numbers as shares of the story's words that come before them."""

    def __init__(self, paragraphs: Sequence[str]) -> None:
        counts = [len(paragraph.split()) for paragraph in paragraphs]
        self.total = sum(counts)
        self._before: list[int] = []
        running = 0
        for count in counts:
            self._before.append(running)
            running += count

    def at(self, paragraph: int) -> float:
        """Where `paragraph` starts, from 0 (the start) to just under 1."""
        return self._before[paragraph - 1] / self.total
