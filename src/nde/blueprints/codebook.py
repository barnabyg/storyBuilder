"""The codebook: every code a blueprint may use, at version SBF1.

A new version is released only deliberately. Blueprints name the version they use, so
blueprints made under different versions are never mixed by accident.
"""

from typing import Final

from nde.patterns.structure import Ending, Function, TimeJump, Viewpoint

VERSION: Final = "SBF1"
SCALE: Final = 1000

# Scene roles: what a scene mainly does in the story.
SCENE_ROLES: Final[dict[Function, str]] = {
    "setup": "SU",
    "inciting_incident": "II",
    "complication": "CO",
    "escalation": "ES",
    "reversal": "RV",
    "revelation": "RN",
    "climax": "CL",
    "resolution": "RE",
    "coda": "CD",
}

VIEWPOINTS: Final[dict[Viewpoint, str]] = {
    "first_person": "V1",
    "close_third": "VC",
    "distant_third": "VD",
    "shifting": "VS",
}

ENDINGS: Final[dict[Ending, str]] = {
    "as_hoped": "EH",
    "against_hope": "EX",
    "ironic": "EI",
    "open": "EO",
    "twist": "ET",
}

# Story time skipped before a scene.
TIME_JUMPS: Final[dict[TimeJump, str]] = {
    "none": "J0",
    "minutes": "J1",
    "hours": "J2",
    "days": "J3",
    "weeks_or_more": "J4",
}

# Character roles. A character's code is its role letter and its number within that role,
# in order of first appearance: P1, A1, A2 and so on.
CHARACTER_ROLES: Final[dict[str, str]] = {
    "protagonist": "P",
    "antagonist": "A",
    "ally": "L",
    "other": "O",
}
# Who learns a reveal, when it is not a character.
READER: Final = "R"
UNKNOWN: Final = "U"

PAYOFFS: Final[dict[str, str]] = {"fulfilled": "F", "reversed": "R", "ironic": "I"}

# Marker codes.
SCENE: Final = "SC"
ENTERS: Final = "EN"
REVEAL: Final = "RL"
PLANT: Final = "PL"
PAYOFF: Final = "PO"
MAIN_REVERSAL: Final = "MR"
CLIMAX: Final = "CX"
# Reveal flags.
HELD_BACK: Final = "W"
MAJOR: Final = "M"


def reverse[K, V](table: dict[K, V]) -> dict[V, K]:
    return {code: name for name, code in table.items()}
