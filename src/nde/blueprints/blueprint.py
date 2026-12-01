"""A blueprint: one story's structure as markers at positions, with no story content.

The compact text form, one marker per line after three header lines:

    SBF1 W2139 VS ET C1        codebook, word count, viewpoint, ending, protagonist changes
    SRC interlopers            the story the blueprint was encoded from
    ENC openai/gpt-6.2-sol pattern_structure@1    the encoder: model and prompt
    SC 0-182 SU 1>2 J0         scene: start-end, role, tension start>end, time jump before
    EN 0 P1                    character enters: P1 is the first protagonist
    RL 0 R W M                 reveal to the reader, held back (W), major (M)
    PL 0 #1                    detail 1 planted
    PO 958 #1 I                detail 1 pays off: fulfilled (F), reversed (R) or ironic (I)
    MR 412                     main reversal
    CX 958                     climax

Positions are whole thousandths of the way through the story by word count. The codes
are in `codebook`; the terms are in `GLOSSARY.md`.
"""

import re
from collections.abc import Sequence
from itertools import pairwise
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from nde.blueprints import codebook as cb
from nde.llm.config import Strict
from nde.patterns.structure import MAX_TENSION, Positions, StructuralDefinition

type Position = Annotated[int, Field(ge=0, le=cb.SCALE)]
CHARACTER = re.compile(r"^[PALO][1-9]\d*$")


class SceneMarker(Strict):
    code: Literal["SC"] = "SC"
    start: Position
    end: Position
    role: str
    tension_start: int = Field(ge=0, le=MAX_TENSION)
    tension_end: int = Field(ge=0, le=MAX_TENSION)
    jump: str

    @model_validator(mode="after")
    def _known(self) -> Self:
        if self.role not in cb.SCENE_ROLES.values():
            raise ValueError(f"unknown scene role {self.role}")
        if self.jump not in cb.TIME_JUMPS.values():
            raise ValueError(f"unknown time jump {self.jump}")
        if self.end <= self.start:
            raise ValueError(f"a scene must end after it starts, not {self.start}-{self.end}")
        return self

    @property
    def at(self) -> int:
        return self.start


class EntryMarker(Strict):
    code: Literal["EN"] = "EN"
    at: Position
    who: str = Field(pattern=CHARACTER.pattern)


class RevealMarker(Strict):
    code: Literal["RL"] = "RL"
    at: Position
    who: str
    held: bool
    major: bool

    @model_validator(mode="after")
    def _known(self) -> Self:
        if self.who not in {cb.READER, cb.UNKNOWN} and not CHARACTER.match(self.who):
            raise ValueError(f"unknown learner {self.who}")
        return self


class PlantMarker(Strict):
    code: Literal["PL"] = "PL"
    at: Position
    link: int = Field(ge=1)


class PayoffMarker(Strict):
    code: Literal["PO"] = "PO"
    at: Position
    link: int = Field(ge=1)
    kind: str

    @model_validator(mode="after")
    def _known(self) -> Self:
        if self.kind not in cb.PAYOFFS.values():
            raise ValueError(f"unknown payoff kind {self.kind}")
        return self


class PointMarker(Strict):
    code: Literal["MR", "CX"]
    at: Position


type Marker = Annotated[
    SceneMarker | EntryMarker | RevealMarker | PlantMarker | PayoffMarker | PointMarker,
    Field(discriminator="code"),
]
# The order of markers that share a position.
ORDER = (cb.SCENE, cb.ENTERS, cb.PLANT, cb.REVEAL, cb.PAYOFF, cb.MAIN_REVERSAL, cb.CLIMAX)
RANK = {code: rank for rank, code in enumerate(ORDER)}


class Blueprint(Strict):
    codebook: Literal["SBF1"] = cb.VERSION
    source: str = Field(pattern=r"^\S+$")
    encoder: str = Field(min_length=1)
    words: int = Field(ge=1)
    viewpoint: str
    ending: str
    changes: bool
    markers: list[Marker]

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.viewpoint not in cb.VIEWPOINTS.values():
            raise ValueError(f"unknown viewpoint {self.viewpoint}")
        if self.ending not in cb.ENDINGS.values():
            raise ValueError(f"unknown ending {self.ending}")
        scenes = self.scenes()
        if not scenes or scenes[0].start != 0 or scenes[-1].end != cb.SCALE:
            raise ValueError("the scenes must run from 0 to 1000")
        for before, after in pairwise(scenes):
            if after.start != before.end:
                raise ValueError(
                    f"scenes must meet: one ends at {before.end}, the next starts at {after.start}"
                )
        plants = {m.link: m.at for m in self.markers if isinstance(m, PlantMarker)}
        for marker in self.markers:
            if isinstance(marker, PayoffMarker) and not (
                marker.link in plants and plants[marker.link] <= marker.at
            ):
                raise ValueError(f"payoff #{marker.link} has no earlier plant")
        points = [m.code for m in self.markers if isinstance(m, PointMarker)]
        if points.count(cb.CLIMAX) != 1 or points.count(cb.MAIN_REVERSAL) > 1:
            raise ValueError("a blueprint has one climax and at most one main reversal")
        return self

    def scenes(self) -> list[SceneMarker]:
        return [m for m in self.markers if isinstance(m, SceneMarker)]

    def point(self, code: str) -> int | None:
        return next((m.at for m in self.markers if m.code == code), None)

    def scene_at(self, position: int) -> int:
        """The number, from 1, of the scene a position falls in."""
        scenes = self.scenes()
        return next(
            (n for n, s in enumerate(scenes, 1) if s.start <= position < s.end), len(scenes)
        )


def ordered(markers: Sequence[Marker]) -> list[Marker]:
    return sorted(markers, key=lambda m: (m.at, RANK[m.code]))


def _position(positions: Positions, paragraph: int) -> int:
    return round(cb.SCALE * positions.at(paragraph))


def _words(name: str) -> set[str]:
    return {w.strip(".,()'\u2019").casefold() for w in name.split()} - {"the", "of", "mr", "mrs"}


def _character_codes(definition: StructuralDefinition) -> dict[str, str]:
    """Each named character's code, numbered by role in order of first appearance."""
    counts: dict[str, int] = {}
    codes: dict[str, str] = {}
    by_entry = sorted(enumerate(definition.characters), key=lambda c: (c[1].first_paragraph, c[0]))
    for _, character in by_entry:
        letter = cb.CHARACTER_ROLES[character.role]
        counts[letter] = counts.get(letter, 0) + 1
        codes[character.name] = f"{letter}{counts[letter]}"
    return codes


def _learner(name: str, codes: dict[str, str]) -> str:
    if name.strip().casefold() == "reader":
        return cb.READER
    if name in codes:
        return codes[name]
    matches = {code for known, code in codes.items() if _words(known) & _words(name)}
    return matches.pop() if len(matches) == 1 else cb.UNKNOWN


def from_definition(
    definition: StructuralDefinition, paragraphs: Sequence[str], *, source: str, encoder: str
) -> Blueprint:
    """Encode by code: turn a structural definition into a blueprint, dropping all content."""
    positions = Positions(paragraphs)

    def at(paragraph: int) -> int:
        return _position(positions, paragraph)

    starts = [at(scene.first_paragraph) for scene in definition.scenes]
    ends = [*starts[1:], cb.SCALE]
    markers: list[Marker] = [
        SceneMarker(
            start=start,
            end=end,
            role=cb.SCENE_ROLES[scene.function],
            tension_start=scene.tension_start,
            tension_end=scene.tension_end,
            jump=cb.TIME_JUMPS[scene.time_jump_before],
        )
        for scene, start, end in zip(definition.scenes, starts, ends, strict=True)
        # Scenes too short to reach a thousandth are folded into the next.
        if end > start
    ]
    codes = _character_codes(definition)
    markers += [
        EntryMarker(at=at(c.first_paragraph), who=codes[c.name]) for c in definition.characters
    ]
    markers += [
        RevealMarker(
            at=at(r.paragraph), who=_learner(r.learner, codes), held=r.withheld, major=r.major
        )
        for r in definition.reveals
    ]
    setups = sorted(definition.setups, key=lambda s: (s.planted_paragraph, s.payoff_paragraph))
    for link, setup in enumerate(setups, 1):
        markers.append(PlantMarker(at=at(setup.planted_paragraph), link=link))
        markers.append(
            PayoffMarker(at=at(setup.payoff_paragraph), link=link, kind=cb.PAYOFFS[setup.payoff])
        )
    if definition.main_reversal_paragraph is not None:
        markers.append(PointMarker(code="MR", at=at(definition.main_reversal_paragraph)))
    markers.append(PointMarker(code="CX", at=at(definition.climax_paragraph)))
    return Blueprint(
        source=source,
        encoder=encoder,
        words=positions.total,
        viewpoint=cb.VIEWPOINTS[definition.viewpoint],
        ending=cb.ENDINGS[definition.ending],
        changes=definition.protagonist_changes,
        markers=ordered(markers),
    )


def _line(marker: Marker) -> str:
    match marker:
        case SceneMarker():
            return (
                f"SC {marker.start}-{marker.end} {marker.role} "
                f"{marker.tension_start}>{marker.tension_end} {marker.jump}"
            )
        case EntryMarker():
            return f"EN {marker.at} {marker.who}"
        case RevealMarker():
            flags = [cb.HELD_BACK] * marker.held + [cb.MAJOR] * marker.major
            return " ".join(["RL", str(marker.at), marker.who, *flags])
        case PlantMarker():
            return f"PL {marker.at} #{marker.link}"
        case PayoffMarker():
            return f"PO {marker.at} #{marker.link} {marker.kind}"
        case PointMarker():
            return f"{marker.code} {marker.at}"


def render(blueprint: Blueprint) -> str:
    """The compact text form."""
    header = [
        f"{blueprint.codebook} W{blueprint.words} {blueprint.viewpoint} {blueprint.ending} "
        f"C{int(blueprint.changes)}",
        f"SRC {blueprint.source}",
        f"ENC {blueprint.encoder}",
    ]
    return "\n".join(header + [_line(m) for m in blueprint.markers]) + "\n"


class BlueprintError(ValueError):
    pass


def _marker(fields: list[str]) -> Marker:
    code, rest = fields[0], fields[1:]
    match code, rest:
        case "SC", [span, role, tension, jump]:
            start, end = span.split("-")
            low, high = tension.split(">")
            return SceneMarker(
                start=int(start),
                end=int(end),
                role=role,
                tension_start=int(low),
                tension_end=int(high),
                jump=jump,
            )
        case "EN", [at, who]:
            return EntryMarker(at=int(at), who=who)
        case "RL", [at, who, *flags] if set(flags) <= {cb.HELD_BACK, cb.MAJOR}:
            return RevealMarker(
                at=int(at), who=who, held=cb.HELD_BACK in flags, major=cb.MAJOR in flags
            )
        case "PL", [at, link] if link.startswith("#"):
            return PlantMarker(at=int(at), link=int(link[1:]))
        case "PO", [at, link, kind] if link.startswith("#"):
            return PayoffMarker(at=int(at), link=int(link[1:]), kind=kind)
        case (("MR" | "CX"), [at]):
            return PointMarker(code=code, at=int(at))
        case _:
            raise BlueprintError(f"not a marker: {' '.join(fields)}")


def parse(text: str) -> Blueprint:
    """Read the compact text form back."""
    lines = [line.split() for line in text.splitlines() if line.strip()]
    try:
        (version, words, viewpoint, ending, changes), (src, source), (enc, *encoder) = lines[:3]
        if src != "SRC" or enc != "ENC" or not words.startswith("W"):
            raise BlueprintError("the header must be the codebook line, SRC and ENC")
        if changes not in {"C0", "C1"}:
            raise BlueprintError(f"not a change code: {changes}")
        return Blueprint.model_validate(
            {
                "codebook": version,
                "source": source,
                "encoder": " ".join(encoder),
                "words": int(words[1:]),
                "viewpoint": viewpoint,
                "ending": ending,
                "changes": changes == "C1",
                "markers": [_marker(fields) for fields in lines[3:]],
            }
        )
    except BlueprintError:
        raise
    except ValueError as error:
        raise BlueprintError(f"not a blueprint: {error}") from error


ROW_FIELDS = [
    "source",
    "codebook",
    "code",
    "start",
    "end",
    "role",
    "tension_start",
    "tension_end",
    "jump",
    "who",
    "held",
    "major",
    "link",
    "payoff",
]


def rows(blueprint: Blueprint) -> list[dict[str, str | int | bool | None]]:
    """One row per marker, for analysis across many blueprints."""
    out: list[dict[str, str | int | bool | None]] = []
    for marker in blueprint.markers:
        row: dict[str, str | int | bool | None] = dict.fromkeys(ROW_FIELDS)
        row |= {"source": blueprint.source, "codebook": blueprint.codebook, "code": marker.code}
        row["start"] = marker.at
        match marker:
            case SceneMarker():
                row |= {
                    "end": marker.end,
                    "role": marker.role,
                    "tension_start": marker.tension_start,
                    "tension_end": marker.tension_end,
                    "jump": marker.jump,
                }
            case EntryMarker():
                row["who"] = marker.who
            case RevealMarker():
                row |= {"who": marker.who, "held": marker.held, "major": marker.major}
            case PlantMarker():
                row["link"] = marker.link
            case PayoffMarker():
                row |= {"link": marker.link, "payoff": marker.kind}
            case PointMarker():
                pass
        out.append(row)
    return out
