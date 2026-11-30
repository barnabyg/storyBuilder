"""The layered pipeline: a continuity story whose plan also carries the narrative layers.

It makes exactly the continuity plan call first, so with the same seed and models
it shares that plan with the `continuity` condition. A second planner call adds
the layers. The writer gets each scene's layers as plain notes, and every round
of checks adds the layer check to the continuity checks before repair.
"""

import json
from collections.abc import Mapping
from typing import Any, ClassVar, Self, override

from pydantic import Field, JsonValue

from nde.continuity.audit import Audit
from nde.continuity.layers import LayeredPlan, layered_scene_specs, layers_model
from nde.continuity.pipeline import (
    AUDITS,
    SCENE_PROMPT,
    Continuity,
    ContinuityParams,
)
from nde.continuity.plan import ContinuityPlan
from nde.continuity.realisation import LayerAudit, check_layers
from nde.prose.scenes import write_scenes
from nde.runs.config import PromptRef
from nde.stories.baseline_a import BRIEF_VARIABLES, brief_variables
from nde.stories.pipeline import Step, StoryContext, TemplateNeed, derive_seed

LAYERS_STEP = "layers"
LAYERS_FILE = "layers.json"
LAYER_AUDIT: Audit[Any] = Audit(
    "layers", PromptRef(template="continuity_layer_check", version=1), LayerAudit, check_layers
)


class LayeredParams(ContinuityParams):
    layers_prompt: PromptRef = Field(
        default_factory=lambda: PromptRef(template="continuity_layers", version=1)
    )


class Layered(Continuity):
    audits: ClassVar[tuple[Audit[Any], ...]] = (*AUDITS, LAYER_AUDIT)

    def __init__(self, params: LayeredParams) -> None:
        super().__init__(params)
        self.layered = params

    @classmethod
    @override
    def from_params(cls, raw: Mapping[str, JsonValue]) -> Self:
        return cls(LayeredParams.model_validate(raw))

    @override
    def templates(self) -> list[TemplateNeed]:
        return [
            *super().templates(),
            TemplateNeed(self.layered.layers_prompt, BRIEF_VARIABLES | {"plan"}),
        ]

    @override
    def plan(self, ctx: StoryContext) -> ContinuityPlan:
        base = super().plan(ctx)
        step = Step(
            LAYERS_STEP,
            "planner",
            self.layered.layers_prompt,
            brief_variables(ctx.brief) | {"plan": base.describe()},
        )
        layers = ctx.structured(step, layers_model(base), seed=derive_seed(ctx.seed, "layers"))
        ctx.keep(LAYERS_FILE, json.dumps(layers.model_dump(mode="json"), indent=2) + "\n")
        return LayeredPlan.join(base, layers)

    @override
    def write(self, ctx: StoryContext, plan: ContinuityPlan, *, seed: int) -> str:
        if not isinstance(plan, LayeredPlan):
            raise TypeError("the layered pipeline writes from a layered plan")
        return write_scenes(ctx, layered_scene_specs(plan), seed=seed, prompt=SCENE_PROMPT)
