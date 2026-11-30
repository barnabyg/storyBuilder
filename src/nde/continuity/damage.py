"""Planted damage: a finished continuity story with one known fault, for testing reviewers.

The `planted_damage` pipeline makes exactly the continuity calls, so with the same
seed and models it reproduces the `continuity` condition's finished story from the
response cache. It then plants one fault of a chosen kind:

- `scene_order`: two neighbouring middle scenes swap places. Plain code, no model.
- `unintroduced_character`, `knowledge_leak`, `impossible_timing`, `contradiction`
  and `unmotivated_turn`: a model rewrites one chosen paragraph to contain the fault.
- `flowery`: a model rewrites three neighbouring paragraphs in an overwritten style.

Every other paragraph stays exactly as it was. The undamaged and damaged stories
then form a pair whose better story is known, so a reviewer can be scored
without a person reading anything. `damage.json` records what was changed.
"""

import json
import random
from collections.abc import Mapping, Sequence
from typing import Literal, Self, override

from pydantic import Field, JsonValue, model_validator

from nde.continuity.pipeline import Continuity, ContinuityParams
from nde.continuity.plan import ContinuityPlan
from nde.continuity.story import NumberedStory
from nde.llm.config import Strict
from nde.runs.config import PromptRef
from nde.stories.normalise import normalise
from nde.stories.pipeline import Step, StepFailedError, StoryContext, TemplateNeed, derive_seed

type DamageKind = Literal[
    "scene_order",
    "unintroduced_character",
    "knowledge_leak",
    "impossible_timing",
    "contradiction",
    "unmotivated_turn",
    "flowery",
]
DAMAGE_PROMPT = PromptRef(template="planted_damage", version=1)
DAMAGE_VARIABLES = frozenset({"story", "number", "passage", "instruction"})
DAMAGE_FILE = "damage.json"
FLOWERY_PARAGRAPHS = 3
# Scene swaps need a scene before and after the two that move.
MIN_SCENES_TO_SWAP = 4
# Faults go only into paragraphs at least this long, where any are.
MIN_TARGET_WORDS = 15
# How far a rewritten paragraph's length may stray from the original's.
MIN_RATIO, MAX_RATIO = 0.5, 4.0
# Overwriting naturally runs long, so flowery damage may grow further.
FLOWERY_MAX_RATIO = 6.0

INSTRUCTIONS: dict[str, str] = {
    "unintroduced_character": (
        "Rewrite this paragraph so that a new named person, who has not appeared before "
        "and is never introduced, suddenly takes part. Give them a first name, and let them "
        "speak or act as if the reader already knows who they are. Keep the paragraph's "
        "other events."
    ),
    "knowledge_leak": (
        "Rewrite this paragraph so that a character in it plainly acts on, or mentions, a "
        "specific fact that this later passage reveals for the first time:\n\n{context}\n\n"
        "Give no explanation of how they know it. Keep the paragraph's other events."
    ),
    "impossible_timing": (
        "Rewrite this paragraph so that something in it takes a clearly impossible length "
        "of time, far too fast or far too slow, such as bread going mouldy within minutes "
        "or a long journey taking seconds. State it plainly as fact. Keep the paragraph's "
        "other events."
    ),
    "contradiction": (
        "Rewrite this paragraph so that it plainly contradicts a concrete fact this earlier "
        "passage establishes, such as a name, number, place, relationship or physical "
        "detail:\n\n{context}\n\nDo not draw attention to the change. Keep the paragraph's "
        "other events."
    ),
    "unmotivated_turn": (
        "Rewrite this paragraph so that the story's main problem is suddenly solved, or a "
        "major turn happens, by luck or by something nobody set up earlier, with no cause "
        "in the story. Keep the paragraph's length."
    ),
    "flowery": (
        "Rewrite this paragraph in an overwritten, flowery style: several similes and "
        "metaphors, objects and weather with feelings, long ornate sentences and abstract "
        "reflection. Keep exactly the same events and people."
    ),
}


class PlantedDamageParams(ContinuityParams):
    damage: DamageKind


class DamagedPassage(Strict):
    replacement: str = Field(min_length=1, description="the rewritten paragraph")

    @model_validator(mode="after")
    def _one_paragraph(self) -> Self:
        if "\n" in self.replacement.strip():
            raise ValueError("the replacement must be one paragraph, with no line breaks")
        return self


class Change(Strict):
    paragraph: int
    before: str
    after: str


class DamageRecord(Strict):
    kind: str
    # For scene_order: the two scenes that swapped places.
    swapped_scenes: list[int] = Field(default_factory=list[int])
    changes: list[Change] = Field(default_factory=list[Change])


def _rng(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - choosing paragraphs, not cryptography


def _scene_paragraphs(story: NumberedStory, scene: int) -> list[int]:
    return [number for number in range(1, len(story) + 1) if story.scene(number) == scene]


def swap_scenes(story: NumberedStory, seed: int) -> tuple[NumberedStory, list[int]]:
    """Two neighbouring middle scenes, swapped; the first and last scenes stay put."""
    rng = _rng(seed)
    scenes = sorted(set(story.scenes))
    if len(scenes) < MIN_SCENES_TO_SWAP:
        raise ValueError(f"swapping scenes needs at least {MIN_SCENES_TO_SWAP} scenes")
    first = rng.choice(scenes[1:-2])
    second = scenes[scenes.index(first) + 1]
    order = [*scenes]
    at = order.index(first)
    order[at], order[at + 1] = second, first
    paragraphs: list[str] = []
    labels: list[int] = []
    for scene in order:
        for number in _scene_paragraphs(story, scene):
            paragraphs.append(story.paragraph(number))
            labels.append(scene)
    return NumberedStory(tuple(paragraphs), tuple(labels)), [first, second]


def _substantial(story: NumberedStory, numbers: Sequence[int]) -> list[int]:
    """The paragraphs long enough to rewrite, or all of them if none is."""
    long = [n for n in numbers if len(story.paragraph(n).split()) >= MIN_TARGET_WORDS]
    return long or list(numbers)


def _flowery(story: NumberedStory, middle: Sequence[int], rng: random.Random) -> list[int]:
    """Three paragraphs long enough to rewrite, from one middle scene where possible."""
    by_scene: dict[int, list[int]] = {}
    for number in _substantial(story, middle):
        by_scene.setdefault(story.scene(number), []).append(number)
    full = [numbers for numbers in by_scene.values() if len(numbers) >= FLOWERY_PARAGRAPHS]
    if full:
        numbers = rng.choice(full)
        start = rng.randrange(len(numbers) - FLOWERY_PARAGRAPHS + 1)
        return numbers[start : start + FLOWERY_PARAGRAPHS]
    pool = _substantial(story, range(1, len(story) + 1))
    return sorted(rng.sample(pool, min(FLOWERY_PARAGRAPHS, len(pool))))


def targets(story: NumberedStory, kind: str, seed: int) -> tuple[list[int], int | None]:
    """The paragraphs to rewrite, and the paragraph whose content the instruction cites.

    Only paragraphs of at least `MIN_TARGET_WORDS` words are chosen where any exist, so
    a fault is never planted in a one-line reply.
    """
    rng = _rng(seed)
    scenes = sorted(set(story.scenes))
    first, last = scenes[0], scenes[-1]
    numbers = range(1, len(story) + 1)
    middle = [n for n in numbers if story.scene(n) not in {first, last}]
    if kind == "knowledge_leak":
        early = [n for n in middle if story.scene(n) < last - 1] or middle
        target = rng.choice(_substantial(story, early))
        later = [n for n in numbers if story.scene(n) > story.scene(target) + 1]
        return [target], rng.choice(_substantial(story, later or [len(story)]))
    if kind == "contradiction":
        opening = _substantial(story, _scene_paragraphs(story, first))
        later = [n for n in numbers if story.scene(n) > first + 1] or middle
        return [rng.choice(_substantial(story, later))], rng.choice(opening)
    if kind == "unmotivated_turn":
        return [_substantial(story, _scene_paragraphs(story, last))[0]], None
    if kind == "flowery":
        return _flowery(story, middle, rng), None
    pool = [n for n in numbers if story.scene(n) != first]
    return [rng.choice(_substantial(story, pool))], None


def _length_fits(before: str, after: str, *, most: float = MAX_RATIO) -> bool:
    ratio = len(after.split()) / max(1, len(before.split()))
    return MIN_RATIO <= ratio <= most


class PlantedDamage(Continuity):
    def __init__(self, params: PlantedDamageParams) -> None:
        super().__init__(params)
        self.damage = params.damage

    @classmethod
    @override
    def from_params(cls, raw: Mapping[str, JsonValue]) -> Self:
        return cls(PlantedDamageParams.model_validate(raw))

    @override
    def templates(self) -> list[TemplateNeed]:
        needs = super().templates()
        if self.damage != "scene_order":
            needs.append(TemplateNeed(DAMAGE_PROMPT, DAMAGE_VARIABLES))
        return needs

    @override
    def finish(self, ctx: StoryContext, plan: ContinuityPlan, story: str, *, attempt: int) -> str:
        finished = self.finish_numbered(ctx, plan, story, attempt=attempt)
        seed = derive_seed(ctx.seed, "damage", self.damage, ctx.brief.id)
        record = DamageRecord(kind=self.damage)
        if self.damage == "scene_order":
            damaged, swapped = swap_scenes(finished, seed)
            record = record.model_copy(update={"swapped_scenes": swapped})
        else:
            damaged, changes = self._rewrite(ctx, finished, seed)
            record = record.model_copy(update={"changes": changes})
        ctx.keep(DAMAGE_FILE, json.dumps(record.model_dump(mode="json"), indent=2) + "\n")
        return damaged.text

    def _rewrite(
        self, ctx: StoryContext, story: NumberedStory, seed: int
    ) -> tuple[NumberedStory, list[Change]]:
        numbers, context = targets(story, self.damage, seed)
        instruction = INSTRUCTIONS[self.damage].format(
            context="" if context is None else story.paragraph(context)
        )
        changes: list[Change] = []
        damaged = story
        for number in numbers:
            before = story.paragraph(number)
            step = Step(
                f"damage-p{number:03d}",
                "prose",
                DAMAGE_PROMPT,
                {
                    "story": story.render(),
                    "number": str(number),
                    "passage": before,
                    "instruction": instruction,
                },
            )
            seed = derive_seed(ctx.seed, "damage", self.damage, number)
            rewritten = ctx.structured(step, DamagedPassage, seed=seed)
            after = " ".join(normalise(rewritten.replacement).split())
            most = FLOWERY_MAX_RATIO if self.damage == "flowery" else MAX_RATIO
            if after == before or not _length_fits(before, after, most=most):
                raise StepFailedError(
                    step.name, "the damaged paragraph is unchanged or far from its length"
                )
            damaged = damaged.with_paragraph(number, after)
            changes.append(Change(paragraph=number, before=before, after=after))
        return damaged, changes
