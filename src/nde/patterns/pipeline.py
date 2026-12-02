"""The patterned pipeline: a structure from the rulebook, filled with the idea, then written.

1. **Skeleton.** The planner proposes a content-free skeleton for the brief from the
   rulebook. Code checks it against the rulebook and sends it back until it fits.
2. **Fill.** The planner turns the skeleton into a continuity plan for the brief:
   character sheets, a scene clock, and one planned scene per skeleton scene.
3. **Write.** Story Builder's writer writes each scene, with that scene's structure as
   notes and its share of the story's length as its word target. The continuity
   checks and targeted repair then run as usual.
"""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Self, override

from pydantic import Field, JsonValue, ValidationError

from nde.continuity.pipeline import SCENE_PROMPT, Continuity, ContinuityParams
from nde.continuity.plan import ContinuityPlan, continuity_plan_model, scene_specs
from nde.patterns import rules
from nde.patterns.skeleton import Skeleton, render, skeleton_model
from nde.prose.scenes import SceneSpec, write_scenes
from nde.runs.config import ConfigError, PromptRef
from nde.stories.baseline_a import BRIEF_VARIABLES, brief_variables
from nde.stories.pipeline import Step, StoryContext, TemplateNeed, derive_seed

SKELETON_STEP = "skeleton"
FILL_STEP = "plan"


class PatternedParams(ContinuityParams):
    # Relative to the working directory the run starts in.
    rulebook: str = "data/patterns/rulebook.json"
    skeleton_prompt: PromptRef = Field(
        default_factory=lambda: PromptRef(template="pattern_skeleton", version=1)
    )
    fill_prompt: PromptRef = Field(
        default_factory=lambda: PromptRef(template="pattern_plan", version=1)
    )


class PatternedPlan(ContinuityPlan):
    skeleton: Skeleton

    @classmethod
    def join(cls, plan: ContinuityPlan, skeleton: Skeleton) -> "PatternedPlan":
        return cls.model_validate(
            plan.model_dump(mode="json") | {"skeleton": skeleton.model_dump(mode="json")}
        )


def scene_structure(skeleton: Skeleton, number: int) -> str:
    """The structure one scene must carry, as plain notes for its writer."""
    scene = skeleton.scenes[number - 1]
    lines = [
        "The structure this scene must carry:",
        f"- It is the story's {scene.function.replace('_', ' ')}. {scene.purpose}",
        f"- Tension: from {scene.tension_start} to {scene.tension_end}, on a scale of 0 to 4.",
    ]
    if number == skeleton.reversal_scene:
        lines.append("- The story's main reversal happens here.")
    if number == skeleton.climax_scene:
        lines.append("- This is the climax: the point of greatest intensity.")
    for setup in skeleton.setups:
        if setup.plant_scene == number:
            lines.append(f"- Plant, without drawing attention to it: {setup.what}")
        if setup.payoff_scene == number:
            lines.append(f"- Pay off what was planted earlier: {setup.what} ({setup.payoff})")
    lines += [
        f"- {reveal.learner.capitalize()} learns: {reveal.what}"
        + (" This has been held back until now." if reveal.withheld else "")
        for reveal in scene.reveals
    ]
    lines.append("Show this through events and speech; never name the structure in the prose.")
    return "\n".join(lines)


class Patterned(Continuity):
    def __init__(self, params: PatternedParams) -> None:
        super().__init__(params)
        self.patterned = params
        self._rulebook: rules.Rulebook | None = None

    @classmethod
    @override
    def from_params(cls, raw: Mapping[str, JsonValue]) -> Self:
        return cls(PatternedParams.model_validate(raw))

    @override
    def check_inputs(self) -> None:
        self.rulebook()

    def rulebook(self) -> rules.Rulebook:
        if self._rulebook is None:
            path = Path(self.patterned.rulebook)
            try:
                self._rulebook = rules.load(path)
            except (OSError, ValueError, ValidationError) as error:
                raise ConfigError(f"cannot read the rulebook {path}: {error}") from error
        return self._rulebook

    @override
    def templates(self) -> list[TemplateNeed]:
        return [
            *super().templates(),
            TemplateNeed(self.patterned.skeleton_prompt, BRIEF_VARIABLES | {"rules"}),
            TemplateNeed(self.patterned.fill_prompt, BRIEF_VARIABLES | {"skeleton"}),
        ]

    @override
    def plan(self, ctx: StoryContext) -> ContinuityPlan:
        brief = ctx.brief
        rulebook = self.rulebook()
        step = Step(
            SKELETON_STEP,
            "planner",
            self.patterned.skeleton_prompt,
            brief_variables(brief) | {"rules": rules.render(rulebook)},
        )
        model = skeleton_model(rulebook, (brief.min_scenes, brief.max_scenes), brief.target_words)
        skeleton = ctx.structured(step, model, seed=derive_seed(ctx.seed, SKELETON_STEP))
        dumped = skeleton.model_dump(mode="json")
        ctx.keep("skeleton.json", json.dumps(dumped, indent=2) + "\n")
        ctx.keep("skeleton.md", render(skeleton) + "\n")
        count = len(skeleton.scenes)
        fill = Step(
            FILL_STEP,
            "planner",
            self.patterned.fill_prompt,
            brief_variables(brief) | {"skeleton": render(skeleton)},
        )
        base = ctx.structured(fill, continuity_plan_model(count, count), seed=ctx.seed)
        plan = base.model_dump(mode="json")
        ctx.keep("plan.json", json.dumps(plan, indent=2) + "\n")
        ctx.keep("character-sheets.json", json.dumps(plan["characters"], indent=2) + "\n")
        return PatternedPlan.join(base, skeleton)

    @override
    def write(self, ctx: StoryContext, plan: ContinuityPlan, *, seed: int) -> str:
        if not isinstance(plan, PatternedPlan):
            raise TypeError("the patterned pipeline writes from a patterned plan")
        skeleton = plan.skeleton
        target = ctx.brief.target_words
        specs = [
            SceneSpec(
                summary=spec.summary,
                beats=spec.beats,
                notes=f"{scene_structure(skeleton, number)}\n\n{spec.notes or ''}",
                words=max(1, round(target * skeleton.scenes[number - 1].share)),
            )
            for number, spec in enumerate(scene_specs(plan), 1)
        ]
        return write_scenes(ctx, specs, seed=seed, prompt=SCENE_PROMPT)
