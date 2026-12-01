"""Pipelines, registered by the name conditions use for them."""

from collections.abc import Mapping
from typing import Any

from pydantic import JsonValue

from nde.stories.baseline_a import BaselineA
from nde.stories.baseline_b import BaselineB
from nde.stories.baseline_c import BaselineC
from nde.stories.baseline_d import BaselineD
from nde.stories.pipeline import Pipeline, PipelineFactory
from nde.stories.scrambled import BaselineBScrambled


def _continuity(raw: Mapping[str, JsonValue]) -> Pipeline[Any]:
    # Imported on use: its modules import the story pipeline base.
    from nde.continuity.pipeline import Continuity  # noqa: PLC0415

    return Continuity.from_params(raw)


def _layered(raw: Mapping[str, JsonValue]) -> Pipeline[Any]:
    # Imported on use, like the continuity pipeline it extends.
    from nde.continuity.layered import Layered  # noqa: PLC0415

    return Layered.from_params(raw)


def _planted_damage(raw: Mapping[str, JsonValue]) -> Pipeline[Any]:
    # Imported on use, like the continuity pipeline it extends.
    from nde.continuity.damage import PlantedDamage  # noqa: PLC0415

    return PlantedDamage.from_params(raw)


def _patterned(raw: Mapping[str, JsonValue]) -> Pipeline[Any]:
    # Imported on use, like the continuity pipeline it extends.
    from nde.patterns.pipeline import Patterned  # noqa: PLC0415

    return Patterned.from_params(raw)


def _decoded(raw: Mapping[str, JsonValue]) -> Pipeline[Any]:
    # Imported on use, like the continuity pipeline it extends.
    from nde.blueprints.decode import Decoded  # noqa: PLC0415

    return Decoded.from_params(raw)


PIPELINES: dict[str, PipelineFactory] = {
    "baseline_a": BaselineA.from_params,
    "baseline_b": BaselineB.from_params,
    "baseline_c": BaselineC.from_params,
    "baseline_d": BaselineD.from_params,
    "continuity": _continuity,
    "layered": _layered,
    "planted_damage": _planted_damage,
    "patterned": _patterned,
    "decoded": _decoded,
    "baseline_b_scrambled": BaselineBScrambled.from_params,
}
