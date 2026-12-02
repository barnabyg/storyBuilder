"""Decoding: writing a new story from a blueprint and a brief.

The blueprint owns the whole structure, the ending included; the brief supplies only
content: the people, the setting and the situation. The owner decided this on 1 December
2026, after the first round trip showed a brief's own twist ending displacing the
blueprint's main reversal. So every prompt sees the brief without its ending.

1. **Describe.** Code turns the blueprint into plain structural notes, scene by scene:
   each scene's role, share of the length and tension, and the markers inside it with
   where in the scene they fall. The notes carry no content, because the blueprint has
   none.
2. **Fill.** The planner turns the notes and the brief into a continuity plan, with one
   planned scene for each scene of the blueprint. This reuses the pattern pilot's fill
   prompt, `pattern_plan` v1.
3. **Write.** Story Builder's writer writes each scene with its notes and its share of
   the brief's length as its word target. The continuity checks and repair follow.
"""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Final, Literal, Self, override

from pydantic import Field, JsonValue

from nde.blueprints import codebook as cb
from nde.blueprints.blueprint import (
    Blueprint,
    BlueprintError,
    EntryMarker,
    Marker,
    PayoffMarker,
    PlantMarker,
    PointMarker,
    RevealMarker,
    SceneMarker,
    parse,
    render,
)
from nde.continuity.pipeline import SCENE_PROMPT, Continuity, ContinuityParams
from nde.continuity.plan import ContinuityPlan, continuity_plan_model, scene_specs
from nde.prose.scenes import SceneSpec, write_scenes
from nde.runs.config import ConfigError, PromptRef
from nde.schema.brief import Brief
from nde.stories.baseline_a import BRIEF_VARIABLES, brief_variables
from nde.stories.pipeline import Step, StoryContext, TemplateNeed

FILL_STEP = "plan"
ROLES = {code: name.replace("_", " ") for name, code in cb.SCENE_ROLES.items()}
VIEWPOINTS = {code: name.replace("_", " ") for name, code in cb.VIEWPOINTS.items()}
ENDINGS = {code: name.replace("_", " ") for name, code in cb.ENDINGS.items()}
MEANINGS = {code: cb.ENDING_MEANINGS[name] for name, code in cb.ENDINGS.items()}
JUMPS = {code: name.replace("_", " ") for name, code in cb.TIME_JUMPS.items()}
PEOPLE = {code: name for name, code in cb.CHARACTER_ROLES.items()}
PAYOFFS = {
    "F": "fulfilled: it does what it promised",
    "R": "reversed: it turns out the opposite of what it seemed",
    "I": "ironic: it comes true in a way that mocks what it seemed to promise",
}

# Versions of the structural notes, kept so each trial's prompts can be reproduced
# exactly (docs/blueprints.md). 2 names the ending only. 3 explains what the ending means
# and marks the twist. 4 also keeps the main reversal and a later twist apart as two
# turns, after version 3's twist mark drew the main reversal to the end. 5 also ties the
# central question to the twist, after version 4's stories built their middles around a
# problem the protagonist caused, which the encoder read as an ironic ending. Version 5
# gave fewer twists and pulled the main reversal to the end again, so 4 is the default.
NOTES_EXPLAINED: Final = 3
NOTES_SEPARATE_TURNS: Final = 4
NOTES_CENTRAL_QUESTION: Final = 5
NOTES: Final = NOTES_SEPARATE_TURNS


def person(code: str) -> str:
    if code == cb.READER:
        return "the reader"
    if code == cb.UNKNOWN:
        return "someone in the story"
    return f"{code} ({PEOPLE[code[0]]})"


def where(scene: SceneMarker, at: int) -> str:
    """Where a position falls inside its scene, in words."""
    share = (at - scene.start) / (scene.end - scene.start)
    for limit, words in ((0.15, "at the start"), (0.4, "early"), (0.65, "midway"), (0.9, "late")):
        if share < limit:
            return words
    return "at the end"


def _payoff_scene(blueprint: Blueprint, link: int) -> int:
    return next(
        blueprint.scene_at(m.at)
        for m in blueprint.markers
        if isinstance(m, PayoffMarker) and m.link == link
    )


def twist(blueprint: Blueprint) -> RevealMarker | None:
    """The reveal that carries a twist ending: the last major reveal held back until then."""
    if blueprint.ending != "ET":
        return None
    held = [m for m in blueprint.markers if isinstance(m, RevealMarker) and m.held and m.major]
    return held[-1] if held else None


def ending_line(blueprint: Blueprint) -> str:
    return f"{ENDINGS[blueprint.ending]}: {MEANINGS[blueprint.ending]}."


def core(blueprint: Blueprint) -> Blueprint:
    """The blueprint's core: scenes, entries, main reversal, climax, ending and twist.

    The format study (docs/blueprint-format.md) found stories decoded from the core more
    coherent than those decoded from the whole blueprint.
    """
    reveal = twist(blueprint)
    kept = [
        m
        for m in blueprint.markers
        if isinstance(m, SceneMarker | EntryMarker | PointMarker) or m is reveal
    ]
    return blueprint.model_copy(update={"markers": kept})


def two_turns(blueprint: Blueprint) -> tuple[int, RevealMarker] | None:
    """The main reversal's position and the twist, when a blueprint has both."""
    reveal = twist(blueprint)
    reversal = blueprint.point(cb.MAIN_REVERSAL)
    if reveal is None or reversal is None or reversal >= reveal.at:
        return None
    return reversal, reveal


def _two_turns_line(blueprint: Blueprint) -> str:
    turns = two_turns(blueprint)
    if turns is None:
        return ""
    reversal, reveal = turns
    return (
        "This structure has two big turns, and the story needs both: the main reversal, "
        f"at {reversal / cb.SCALE:.0%} in scene {blueprint.scene_at(reversal)}, and the "
        f"twist, at {reveal.at / cb.SCALE:.0%} in scene {blueprint.scene_at(reveal.at)}. The "
        "main reversal is the biggest turn in the protagonist's fortunes or relationships. "
        "The twist comes later and recasts it; it does not replace it, and the main "
        "reversal is not held back to the end to serve as the twist."
    )


def _central_question_line(blueprint: Blueprint) -> str:
    if twist(blueprint) is None:
        return ""
    return (
        "The central question is the one the twist answers. Raise it early and keep the "
        "whole story driving towards it, so the twist's answer settles it. Do not build "
        "the story around trouble the protagonist causes by their own mistake: a central "
        "question about putting right a problem the characters made themselves ends in "
        "irony, not a twist."
    )


def _reversal_note(blueprint: Blueprint, notes: int) -> str:
    text = "The story's main reversal."
    if notes >= NOTES_SEPARATE_TURNS:
        text = (
            "The story's main reversal: the biggest turn in the protagonist's fortunes or "
            "relationships."
        )
        turns = two_turns(blueprint)
        if turns is not None:
            text += (
                f" The twist in scene {blueprint.scene_at(turns[1].at)} comes later and "
                "does not replace it."
            )
    return text


def _twist_note(blueprint: Blueprint, notes: int) -> str:
    text = " This is the twist the ending turns on."
    turns = two_turns(blueprint)
    if notes >= NOTES_SEPARATE_TURNS and turns is not None:
        text += (
            " It is a second turn, separate from the main reversal in scene "
            f"{blueprint.scene_at(turns[0])}: it recasts that reversal rather than replacing "
            "it."
        )
    return text


def _note(blueprint: Blueprint, marker: Marker, notes: int) -> str:
    text = ""
    match marker:
        case EntryMarker():
            text = f"{person(marker.who)} first appears."
        case RevealMarker():
            text = f"A fact comes out to {person(marker.who)}"
            text += ", held back until now" if marker.held else ""
            text += "; it changes how the story is understood." if marker.major else "."
            if notes >= NOTES_EXPLAINED and marker is twist(blueprint):
                text += _twist_note(blueprint, notes)
        case PlantMarker():
            text = (
                f"Plant detail #{marker.link} without drawing attention to it; it pays off "
                f"in scene {_payoff_scene(blueprint, marker.link)}."
            )
        case PayoffMarker():
            text = f"Pay off detail #{marker.link}, {PAYOFFS[marker.kind]}."
        case PointMarker(code="MR"):
            text = _reversal_note(blueprint, notes)
        case PointMarker():
            text = "The climax: the point of greatest intensity."
        case SceneMarker():
            pass
    return text


def scene_lines(blueprint: Blueprint, number: int, notes: int = NOTES) -> list[str]:
    """One scene's structural notes, as the given version of the notes writes them."""
    scene = blueprint.scenes()[number - 1]
    lines = [
        f"Scene {number}: {ROLES[scene.role]}, from {scene.start / cb.SCALE:.0%} for "
        f"{(scene.end - scene.start) / cb.SCALE:.0%} of the story, tension {scene.tension_start} "
        f"to {scene.tension_end} on a scale of 0 to 4."
    ]
    if scene.jump != "J0":
        lines.append(f"  Story time skipped before it: {JUMPS[scene.jump]}.")
    lines += [
        f"  {where(scene, m.at).capitalize()}: {_note(blueprint, m, notes)}"
        for m in blueprint.markers
        if not isinstance(m, SceneMarker) and blueprint.scene_at(m.at) == number
    ]
    return lines


def describe(blueprint: Blueprint, notes: int = NOTES) -> str:
    """The whole blueprint as plain structural notes, for the planner."""
    explained = notes >= NOTES_EXPLAINED
    ending = ending_line(blueprint) if explained else f"{ENDINGS[blueprint.ending]}."
    people = sorted(
        {m.who for m in blueprint.markers if isinstance(m, EntryMarker)},
        key=lambda c: ("PALO".index(c[0]), int(c[1:])),
    )
    lines = [
        f"Viewpoint: {VIEWPOINTS[blueprint.viewpoint]}. Ending: {ending} "
        + (
            "The protagonist is changed by the end."
            if blueprint.changes
            else "The protagonist is not changed by the end."
        ),
        "People, by role: " + ", ".join(person(code) for code in people) + ". Each code is "
        "one person or group. Match each to someone in the brief where the brief has them, "
        "and invent the rest to suit the brief.",
        "Details are numbered #1, #2 and so on; each is planted once and paid off once.",
    ]
    if notes >= NOTES_SEPARATE_TURNS and two_turns(blueprint) is not None:
        lines.insert(1, _two_turns_line(blueprint))
    if notes >= NOTES_CENTRAL_QUESTION and twist(blueprint) is not None:
        lines.insert(1, _central_question_line(blueprint))
    for number in range(1, len(blueprint.scenes()) + 1):
        lines += scene_lines(blueprint, number, notes)
    return "\n".join(lines)


class DecodingBrief(Brief):
    """A brief whose ending is set by the blueprint, so it supplies content only."""

    structure_ending: str = Field(min_length=1)

    @override
    def describe(self) -> str:
        lines = [line for line in super().describe().splitlines() if not line.startswith("Ending")]
        return "\n".join([*lines, f"Ending: {self.structure_ending}"])


def decoding_brief(brief: Brief, blueprint: Blueprint, notes: int = NOTES) -> DecodingBrief:
    change = "is" if blueprint.changes else "is not"
    head = "set by the story's structure, not by this brief:"
    ending = (
        f"{head} {ending_line(blueprint)} The protagonist {change} changed by the end."
        if notes >= NOTES_EXPLAINED
        else f"{head} {ENDINGS[blueprint.ending]}, and the protagonist {change} changed by the end."
    )
    if notes >= NOTES_SEPARATE_TURNS and two_turns(blueprint) is not None:
        ending += " " + _two_turns_line(blueprint)
    if notes >= NOTES_CENTRAL_QUESTION and twist(blueprint) is not None:
        ending += " " + _central_question_line(blueprint)
    return DecodingBrief.model_validate(brief.model_dump() | {"structure_ending": ending})


class DecodedParams(ContinuityParams):
    # Relative to the working directory the run starts in.
    blueprint: str
    fill_prompt: PromptRef = Field(
        default_factory=lambda: PromptRef(template="pattern_plan", version=1)
    )
    # Which version of the structural notes the prompts get; see NOTES.
    notes: Literal[2, 3, 4, 5] = NOTES
    # The format study (docs/blueprint-format.md): a text file of meaning notes, made by
    # `nde blueprints draft-notes`, added to the structural notes and the brief's ending.
    # Relative to the working directory the run starts in.
    meaning: str | None = None


class DecodedPlan(ContinuityPlan):
    blueprint: Blueprint

    @classmethod
    def join(cls, plan: ContinuityPlan, blueprint: Blueprint) -> "DecodedPlan":
        return cls.model_validate(
            plan.model_dump(mode="json") | {"blueprint": blueprint.model_dump(mode="json")}
        )


class Decoded(Continuity):
    def __init__(self, params: DecodedParams) -> None:
        super().__init__(params)
        self.decoded = params
        self._blueprint: Blueprint | None = None
        self._meaning: str | None = None

    @classmethod
    @override
    def from_params(cls, raw: Mapping[str, JsonValue]) -> Self:
        return cls(DecodedParams.model_validate(raw))

    @override
    def check_inputs(self) -> None:
        self.blueprint()
        self.meaning()

    def meaning(self) -> str:
        """The meaning notes, or nothing when the run has none."""
        if self.decoded.meaning is None:
            return ""
        if self._meaning is None:
            path = Path(self.decoded.meaning)
            try:
                self._meaning = path.read_text(encoding="utf-8").strip()
            except OSError as error:
                raise ConfigError(f"cannot read the meaning notes {path}: {error}") from error
        return self._meaning

    def blueprint(self) -> Blueprint:
        if self._blueprint is None:
            path = Path(self.decoded.blueprint)
            try:
                self._blueprint = parse(path.read_text(encoding="utf-8"))
            except (OSError, BlueprintError) as error:
                raise ConfigError(f"cannot read the blueprint {path}: {error}") from error
        return self._blueprint

    @override
    def templates(self) -> list[TemplateNeed]:
        return [
            *super().templates(),
            TemplateNeed(self.decoded.fill_prompt, BRIEF_VARIABLES | {"skeleton"}),
        ]

    @override
    def plan(self, ctx: StoryContext) -> ContinuityPlan:
        blueprint = self.blueprint()
        # The rest of the story's steps, writing and repair included, see this brief too.
        version = self.decoded.notes
        ctx.brief = decoding_brief(ctx.brief, blueprint, version)
        notes = describe(blueprint, version)
        meaning = self.meaning()
        if meaning:
            heading = "What the structure means:"
            notes = f"{notes}\n{heading}\n{meaning}"
            ending = f"{ctx.brief.structure_ending} {heading} {' '.join(meaning.splitlines())}"
            ctx.brief = ctx.brief.model_copy(update={"structure_ending": ending})
        ctx.keep("blueprint.sbf", render(blueprint))
        ctx.keep("blueprint.md", notes + "\n")
        count = len(blueprint.scenes())
        fill = Step(
            FILL_STEP,
            "planner",
            self.decoded.fill_prompt,
            brief_variables(ctx.brief) | {"skeleton": notes},
        )
        base = ctx.structured(fill, continuity_plan_model(count, count), seed=ctx.seed)
        plan = base.model_dump(mode="json")
        ctx.keep("plan.json", json.dumps(plan, indent=2) + "\n")
        ctx.keep("character-sheets.json", json.dumps(plan["characters"], indent=2) + "\n")
        return DecodedPlan.join(base, blueprint)

    @override
    def write(self, ctx: StoryContext, plan: ContinuityPlan, *, seed: int) -> str:
        if not isinstance(plan, DecodedPlan):
            raise TypeError("the decoded pipeline writes from a decoded plan")
        blueprint = plan.blueprint
        version = self.decoded.notes
        target = ctx.brief.target_words
        specs = [
            SceneSpec(
                summary=spec.summary,
                beats=spec.beats,
                notes=f"The structure this scene must carry:\n"
                f"{chr(10).join(scene_lines(blueprint, number, version))}\n"
                "Show this through events and speech; never name the structure in the prose."
                f"\n\n{spec.notes or ''}",
                words=max(1, round(target * (scene.end - scene.start) / cb.SCALE)),
            )
            for number, (spec, scene) in enumerate(
                zip(scene_specs(plan), blueprint.scenes(), strict=True), 1
            )
        ]
        return write_scenes(ctx, specs, seed=seed, prompt=SCENE_PROMPT)
