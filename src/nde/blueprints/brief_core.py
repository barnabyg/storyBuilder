"""Expose only validated structural fields of an assigned SBF1 core to brief generation."""

from pathlib import Path
from typing import cast

from nde.blueprints import codebook as cb
from nde.blueprints import decode
from nde.blueprints.blueprint import (
    Blueprint,
    EntryMarker,
    Marker,
    PointMarker,
    RevealMarker,
    SceneMarker,
    ordered,
    parse,
)
from nde.patterns.structure import MAX_TENSION

DIRECT = (
    "Invent an original brief and its outline together, directly from the seed and assigned "
    "structure. Honour the viewpoint, ending, protagonist change, order and relative timing. "
    "Give the turns concrete causes. Keep the brief readable on its own, without structural "
    "labels. Separately map every marker ID to what happens in the outline. Several markers "
    "may share an event."
)


def _describe(marker: Marker) -> str:
    match marker:
        case SceneMarker():
            return (
                f"{marker.start}-{marker.end} {decode.ROLES[marker.role]} scene, "
                f"tension {marker.tension_start} to {marker.tension_end} (0-{MAX_TENSION}), "
                f"time skipped before it: {decode.JUMPS[marker.jump]}"
            )
        case EntryMarker():
            return f"{marker.at} first appearance of {decode.person(marker.who)}"
        case PointMarker(code="MR"):
            return f"{marker.at} main reversal"
        case PointMarker():
            return f"{marker.at} climax"
        case RevealMarker():
            return f"{marker.at} withheld twist revealed to {decode.person(marker.who)}"
        case _:
            raise ValueError(f"unexpected core marker {marker.code}")


def load_core(path: Path) -> dict[str, object]:
    return project_core(parse(path.read_text(encoding="utf-8")))


def project_core(blueprint: Blueprint) -> dict[str, object]:
    """Project through the codebook, omitting even the source word count and encoder."""
    blueprint = decode.core(blueprint)
    return {
        "viewpoint": decode.VIEWPOINTS[blueprint.viewpoint],
        "ending": decode.ending_line(blueprint),
        "protagonist_changes": blueprint.changes,
        "positions": f"0 to {cb.SCALE} by share of story length",
        "markers": {
            f"M{i}": _describe(marker)
            for i, marker in enumerate(ordered(blueprint.markers), start=1)
        },
    }


def marker_ids(core: dict[str, object]) -> list[str]:
    """IDs in narrative order for checking coverage in a generated mapping."""
    return list(cast(dict[str, str], core["markers"]))
