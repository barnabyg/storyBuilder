"""A draft blueprint format, for testing which fields encoders agree on.

Issue 118's format study (2 December 2026). The current codebook (SBF1) was encoded by
two model families with the scene breaks marked: they agreed on scene breaks and the
main reversal, but not on the ending code, scene roles, the climax or how many reveals
and planted details to record (docs/blueprint-format.md). This draft asks for:

- the central question, by kind, opposition and where it is raised and answered;
- the ending as plain answers rather than one label;
- typed turns, with one main turn and the twist kept apart from it;
- six scene functions instead of nine;
- only key reveals and payoffs, under stated rules.

Draft 2 (prompt `blueprint_draft` v2) splits draft 1's late recast into a late reveal (a
twist) and the protagonist's realisation (an epiphany), after the two families disagreed
on it in stories that end in an epiphany, and tightens the rules for scenes, payoffs and
the question's kind.

Draft 3 removes turn and payoff quotas, separates inference from confirmation,
and allows a disclosure to coincide with the main turn. Its persisted
confirmation_paragraph uses the inherited twist_paragraph attribute internally.

It is a draft for measurement, not a codebook version. Code turns paragraph citations
into thousandths, as for SBF1, and compares two encodings of the same text field by field.
"""

from collections.abc import Callable, Sequence
from itertools import pairwise
from typing import Annotated, Any, Literal, Self, cast

from pydantic import BaseModel, ConfigDict, Field, GetPydanticSchema, create_model, model_validator

from nde.llm.config import Strict
from nde.patterns.structure import MAX_TENSION, Positions, StructuralDefinition, Viewpoint

type DraftFunction = Literal["setup", "inciting", "rising", "turn", "climax", "resolution"]
type QuestionKind = Literal["goal", "danger", "relationship", "truth", "choice"]
type Opposition = Literal["person", "nature", "society", "self", "fate"]
type Outcome = Literal["wanted", "not_wanted", "mixed", "unclear"]
type TurnKind = Literal["fortune", "relationship", "knowledge", "decision"]
MAX_TURNS = 4
MAX_TURN_SIZE = 3

# SBF1's nine scene roles, folded into the draft's six, so both can be compared alike.
FOLDED: dict[str, DraftFunction] = {
    "setup": "setup",
    "inciting_incident": "inciting",
    "complication": "rising",
    "escalation": "rising",
    "reversal": "turn",
    "revelation": "turn",
    "climax": "climax",
    "resolution": "resolution",
    "coda": "resolution",
}


class CentralQuestion(Strict):
    question: str = Field(min_length=1, description="the question, in one sentence")
    holder: str = Field(min_length=1, description="the protagonist's name")
    kind: QuestionKind
    opposition: Opposition
    raised_paragraph: int = Field(ge=1)
    answered_paragraph: int = Field(ge=1)


class EndingAnswers(Strict):
    answered: bool
    outcome: Outcome
    late_recast: bool
    self_caused: bool
    defeats_intent: bool


class EndingAnswersV2(Strict):
    answered: bool
    outcome: Outcome
    late_reveal: bool = Field(description="a held-back fact comes out in the last fifth")
    realisation: bool = Field(description="the protagonist comes to see things differently")
    self_caused: bool
    defeats_intent: bool


class Turn(Strict):
    paragraph: int = Field(ge=1)
    kind: TurnKind
    better: bool = Field(description="whether it is better for the protagonist")
    size: int = Field(ge=1, le=MAX_TURN_SIZE)
    main: bool = Field(description="exactly one turn is the main turn")
    summary: str = Field(min_length=1, description="what changes, in one sentence")


class DraftScene(Strict):
    first_paragraph: int = Field(ge=1)
    function: DraftFunction
    tension_start: int = Field(ge=0, le=MAX_TENSION)
    tension_end: int = Field(ge=0, le=MAX_TENSION)


class DraftCharacter(Strict):
    name: str = Field(min_length=1)
    role: Literal["protagonist", "antagonist", "ally", "other"]
    first_paragraph: int = Field(ge=1)


class KeyReveal(Strict):
    fact: str = Field(min_length=1, description="what comes out, in one sentence")
    learner: str = Field(min_length=1, description='"reader", or a character\'s name')
    paragraph: int = Field(ge=1)
    withheld: bool


class Payoff(Strict):
    detail: str = Field(min_length=1, description="the planted detail, in a few words")
    planted_paragraph: int = Field(ge=1)
    payoff_paragraph: int = Field(ge=1)


class _Draft(Strict):
    central_question: CentralQuestion
    turns: list[Turn] = Field(min_length=1, max_length=MAX_TURNS)
    twist_paragraph: int | None
    climax_paragraph: int = Field(ge=1)
    scenes: list[DraftScene] = Field(min_length=1)
    characters: list[DraftCharacter]
    key_reveals: list[KeyReveal]
    payoffs: list[Payoff]
    viewpoint: Viewpoint
    protagonist_changes: bool

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        self.check_scenes()
        if sum(turn.main for turn in self.turns) != 1:
            raise ValueError("exactly one turn must be the main turn")
        if self.twist_paragraph is not None and self.twist_paragraph == self.main_turn().paragraph:
            raise ValueError("the twist is never also the main turn")
        return self

    def check_scenes(self) -> None:
        starts = [scene.first_paragraph for scene in self.scenes]
        if starts[0] != 1:
            raise ValueError("the first scene must start at paragraph 1")
        if any(b <= a for a, b in pairwise(starts)):
            raise ValueError("scenes must start at increasing paragraphs")

    def main_turn(self) -> Turn:
        return next(turn for turn in self.turns if turn.main)

    def cited(self) -> list[int]:
        question = self.central_question
        cited = [question.raised_paragraph, question.answered_paragraph, self.climax_paragraph]
        cited += [turn.paragraph for turn in self.turns]
        cited += [] if self.twist_paragraph is None else [self.twist_paragraph]
        cited += [scene.first_paragraph for scene in self.scenes]
        cited += [character.first_paragraph for character in self.characters]
        cited += [reveal.paragraph for reveal in self.key_reveals]
        for payoff in self.payoffs:
            cited += [payoff.planted_paragraph, payoff.payoff_paragraph]
        return cited


class DraftDefinition(_Draft):
    ending: EndingAnswers


class DraftDefinitionV2(_Draft):
    ending: EndingAnswersV2


class DraftDefinitionV3(DraftDefinitionV2):
    model_config = ConfigDict(serialize_by_alias=True)
    turns: list[Turn]
    inference_paragraph: int | None
    inference_evidence: str | None
    twist_paragraph: int | None = Field(alias="confirmation_paragraph")
    confirmation_evidence: str | None

    def cited(self) -> list[int]:
        extra = [] if self.inference_paragraph is None else [self.inference_paragraph]
        return super().cited() + extra

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        self.check_scenes()
        if sum(t.main for t in self.turns) != int(bool(self.turns)):
            raise ValueError("mark one main turn when turns exist")
        for paragraph, evidence in (
            (self.inference_paragraph, self.inference_evidence),
            (self.twist_paragraph, self.confirmation_evidence),
        ):
            if (paragraph is None) != (evidence is None) or (
                evidence is not None and not evidence.strip()
            ):
                raise ValueError("each twist citation needs evidence, or both must be null")
        if self.twist_paragraph is not None and (
            self.inference_paragraph is None or self.inference_paragraph > self.twist_paragraph
        ):
            raise ValueError("inference must occur by confirmation, possibly in the same paragraph")
        if any(p.payoff_paragraph <= p.planted_paragraph for p in self.payoffs):
            raise ValueError("cite a distinct later payoff paragraph")
        if self.ending.answered and (
            self.central_question.answered_paragraph < self.central_question.raised_paragraph
        ):
            raise ValueError("answer precedes question")
        return self


class ExplainedPayoff(Payoff):
    explanation: str = Field(
        pattern=r"\S", description="How the planted detail enables or explains the later event"
    )


class DraftDefinitionV4(DraftDefinitionV3):
    # Keep the inherited mutable list interface while requiring the richer wire format.
    payoffs: Annotated[
        list[Payoff],
        GetPydanticSchema(lambda _, handler: handler.generate_schema(list[ExplainedPayoff])),
    ]


def schema(version: int) -> type[DraftDefinition | DraftDefinitionV2]:
    match version:
        case 1:
            return DraftDefinition
        case 2:
            return DraftDefinitionV2
        case 3:
            return DraftDefinitionV3
        case 4:
            return DraftDefinitionV4
        case _:
            raise ValueError(f"unknown draft version {version}")


def bounded(paragraphs: int, version: int = 1) -> type[DraftDefinition | DraftDefinitionV2]:
    """The draft schema, rejecting citations of paragraphs the story does not have."""
    base = schema(version)

    def check[D: _Draft](definition: D) -> D:
        bad = sorted({n for n in definition.cited() if not 1 <= n <= paragraphs})
        if bad:
            raise ValueError(f"paragraphs {bad} do not exist; the story has 1 to {paragraphs}")
        return definition

    validator = cast("Callable[..., Any]", model_validator(mode="after")(check))
    return create_model(
        base.__name__, __base__=base, __validators__={"_citations_exist": validator}
    )


def ending_code(ending: EndingAnswers | EndingAnswersV2) -> str:
    """The SBF1 ending code the answers imply, so the two can be compared.

    Draft 2's epiphany has no SBF1 code; it is reported as EE.
    """
    if not ending.answered:
        return "EO"
    if isinstance(ending, EndingAnswersV2):
        if ending.late_reveal:
            return "ET"
        if ending.realisation:
            return "EE"
    elif ending.late_recast and not ending.self_caused:
        return "ET"
    if ending.defeats_intent:
        return "EI"
    return "EH" if ending.outcome == "wanted" else "EX"


# Positions within this many thousandths count as the same point; scene breaks within
# BREAK_TOLERANCE. The same tolerances as the round trip (roundtrip.py).
POINT_TOLERANCE = 100
BREAK_TOLERANCE = 50
SCALE = 1000


class Reading(BaseModel):
    """One encoding of one story, as positions and codes, for comparing encoders."""

    scenes: list[tuple[int, str]]
    climax: int
    main_turn: int | None
    reveals: list[int]
    details: list[tuple[int, int]]
    ending: str
    viewpoint: str
    changes: bool
    # The draft's own fields; None for an SBF1 reading.
    question: tuple[str, str] | None = None
    answered_at: int | None = None
    answers: dict[str, str] | None = None
    main_kind: str | None = None
    twist: int | None = None
    # Draft 3 only. A pair of nulls differs from a legacy unsplit reading.
    disclosure: tuple[int | None, int | None] | None = None
    turns: list[int] | None = None


def _at(positions: Positions) -> Callable[[int], int]:
    return lambda paragraph: round(positions.at(paragraph) * SCALE)


def read_sbf1(definition: StructuralDefinition, paragraphs: Sequence[str]) -> Reading:
    at = _at(Positions(paragraphs))
    reversal = definition.main_reversal_paragraph
    return Reading(
        scenes=[(at(s.first_paragraph), FOLDED[s.function]) for s in definition.scenes],
        climax=at(definition.climax_paragraph),
        main_turn=None if reversal is None else at(reversal),
        reveals=[at(r.paragraph) for r in definition.reveals if r.major],
        details=[(at(s.planted_paragraph), at(s.payoff_paragraph)) for s in definition.setups],
        ending={"as_hoped": "EH", "against_hope": "EX", "ironic": "EI", "open": "EO"}.get(
            definition.ending, "ET"
        ),
        viewpoint=definition.viewpoint,
        changes=definition.protagonist_changes,
    )


def read_draft(
    definition: DraftDefinition | DraftDefinitionV2, paragraphs: Sequence[str]
) -> Reading:
    at = _at(Positions(paragraphs))
    question, ending = definition.central_question, definition.ending
    main = definition.main_turn() if definition.turns else None
    twist = None if definition.twist_paragraph is None else at(definition.twist_paragraph)
    disclosure = None
    if isinstance(definition, DraftDefinitionV3):
        first = definition.inference_paragraph
        disclosure = (None if first is None else at(first), twist)
        twist = None
    return Reading(
        scenes=[(at(s.first_paragraph), s.function) for s in definition.scenes],
        climax=at(definition.climax_paragraph),
        main_turn=at(main.paragraph) if main else None,
        reveals=[at(r.paragraph) for r in definition.key_reveals],
        details=[(at(p.planted_paragraph), at(p.payoff_paragraph)) for p in definition.payoffs],
        ending=ending_code(ending),
        viewpoint=definition.viewpoint,
        changes=definition.protagonist_changes,
        question=(question.kind, question.opposition),
        answered_at=at(question.answered_paragraph),
        answers={key: str(value) for key, value in ending.model_dump().items()},
        main_kind=main.kind if main else None,
        twist=twist,
        disclosure=disclosure,
        turns=[at(turn.paragraph) for turn in definition.turns],
    )


def _near(a: int | None, b: int | None, tolerance: int = POINT_TOLERANCE) -> bool:
    return a is not None and b is not None and abs(a - b) <= tolerance


def _recall[T](wanted: Sequence[T], offered: Sequence[T], close: Callable[[T, T], bool]) -> float:
    """The share of wanted items that find a close offered item, each used once."""
    if not wanted:
        return 1.0 if not offered else 0.0
    free = list(offered)
    hits = 0
    for item in wanted:
        hit = next((o for o in free if close(item, o)), None)
        if hit is not None:
            free.remove(hit)
            hits += 1
    return hits / len(wanted)


def _both_ways[T](a: Sequence[T], b: Sequence[T], close: Callable[[T, T], bool]) -> float:
    return (_recall(a, b, close) + _recall(b, a, close)) / 2


def _role_at(scenes: Sequence[tuple[int, str]], at: int) -> str:
    return [role for start, role in scenes if start <= at][-1]


def _roles(a: Reading, b: Reading) -> float:
    """The share of scenes whose middle falls in a scene of the same role, both ways."""

    def one_way(x: Reading, y: Reading) -> float:
        ends = [start for start, _ in x.scenes[1:]] + [SCALE]
        hits = [
            _role_at(y.scenes, (start + end) // 2) == role
            for (start, role), end in zip(x.scenes, ends, strict=True)
        ]
        return sum(hits) / len(hits)

    return (one_way(a, b) + one_way(b, a)) / 2


def agreement(a: Reading, b: Reading) -> dict[str, float]:
    """How far two readings of the same story agree, field by field, from 0 to 1."""
    breaks_a, breaks_b = [s for s, _ in a.scenes[1:]], [s for s, _ in b.scenes[1:]]
    fields: dict[str, float] = {
        "scene breaks": _both_ways(breaks_a, breaks_b, lambda x, y: abs(x - y) <= BREAK_TOLERANCE),
        "scene roles (six)": _roles(a, b),
        "climax": float(_near(a.climax, b.climax)),
        "main turn": float(
            (a.main_turn is None and b.main_turn is None) or _near(a.main_turn, b.main_turn)
        ),
        "ending code": float(a.ending == b.ending),
        "key reveals": _both_ways(a.reveals, b.reveals, _near),
        "details": _both_ways(
            a.details, b.details, lambda x, y: _near(x[0], y[0]) and _near(x[1], y[1])
        ),
        "viewpoint": float(a.viewpoint == b.viewpoint),
        "protagonist changes": float(a.changes == b.changes),
    }
    if a.answers is not None and b.answers is not None:
        for key, value in a.answers.items():
            fields[f"ending: {key}"] = float(value == b.answers[key])
    if a.question is not None and b.question is not None:
        fields["question kind"] = float(a.question[0] == b.question[0])
        fields["opposition"] = float(a.question[1] == b.question[1])
        fields["question answered at"] = float(_near(a.answered_at, b.answered_at))
        fields["main turn kind"] = float(a.main_kind == b.main_kind)
        if a.disclosure is None and b.disclosure is None:
            fields["twist"] = float(
                (a.twist is None and b.twist is None) or _near(a.twist, b.twist)
            )
        elif a.disclosure is not None and b.disclosure is not None:
            for label, x, y in zip(
                ("inference", "confirmation"), a.disclosure, b.disclosure, strict=True
            ):
                fields[label] = float((x is None and y is None) or _near(x, y))
    if a.turns is not None and b.turns is not None:
        fields["all turns"] = _both_ways(a.turns, b.turns, _near)
    return fields


def counts(reading: Reading) -> str:
    scenes, reveals, details = len(reading.scenes), len(reading.reveals), len(reading.details)
    return f"{scenes} scenes, {reveals} reveals, {details} details"


# The meaning notes: what a draft encoding says the structure means, in codes and plain
# words, with no story content, for a decoder to add to its positional notes.
_KINDS: dict[QuestionKind, str] = {
    "goal": "a goal question: will the protagonist get or achieve something",
    "danger": "a danger question: will the protagonist survive or escape",
    "relationship": "a relationship question: will a bond form, hold or break",
    "truth": "a truth question: will a hidden truth come out, or stay hidden",
    "choice": "a choice question: what will the protagonist decide to do",
}
_OPPOSITION: dict[Opposition, str] = {
    "person": "another person",
    "nature": "nature",
    "society": "society",
    "self": "the protagonist's own nature or fears",
    "fate": "chance, or forces no one controls",
}
_TURNS: dict[TurnKind, str] = {
    "fortune": "the protagonist's prospects change",
    "relationship": "how the characters stand with one another changes",
    "knowledge": "what the characters or the reader understand changes",
    "decision": "the protagonist commits to a new course",
}
_OUTCOMES: dict[Outcome, str] = {
    "wanted": "the protagonist gets what they wanted",
    "not_wanted": "the protagonist does not get what they wanted",
    "mixed": "the protagonist gets some of what they wanted",
    "unclear": "whether the protagonist gets what they wanted is left unclear",
}


def meaning_lines(
    definition: DraftDefinition | DraftDefinitionV2,
    paragraphs: Sequence[str],
    scene_at: Callable[[int], int],
) -> list[str]:
    """The meaning notes; `scene_at` gives a position's scene in the decoder's blueprint."""
    at = _at(Positions(paragraphs))
    question, ending = definition.central_question, definition.ending

    def where(paragraph: int) -> str:
        position = at(paragraph)
        return f"at {position / SCALE:.0%} (scene {scene_at(position)})"

    lines = [
        f"The central question is {_KINDS[question.kind]}. What opposes the protagonist is "
        f"{_OPPOSITION[question.opposition]}. It is raised {where(question.raised_paragraph)} "
        f"and answered {where(question.answered_paragraph)}.",
    ]
    answers = [
        "the question is answered" if ending.answered else "the question is left open",
        _OUTCOMES[ending.outcome],
    ]
    if ending.self_caused:
        answers.append("the outcome comes mainly from the protagonist's own choices or actions")
    if ending.defeats_intent:
        answers.append("it turns the protagonist's own intentions against what they meant")
    if isinstance(ending, EndingAnswersV2):
        if ending.late_reveal:
            answers.append("a fact held back until the end comes out and recasts what came before")
        if ending.realisation:
            answers.append("the protagonist comes to see themselves or their situation anew")
    elif ending.late_recast:
        answers.append("something revealed at the end makes the earlier events read differently")
    lines.append("The ending: " + "; ".join(answers) + ".")
    if isinstance(definition, DraftDefinitionV3):
        for label, paragraph in (
            ("First supported inference", definition.inference_paragraph),
            ("Confirmation", definition.twist_paragraph),
        ):
            lines.append(
                f"{label} {where(paragraph)}." if paragraph else f"{label} not established."
            )
    for turn in sorted(definition.turns, key=lambda t: t.paragraph):
        lines.append(
            f"A turn {where(turn.paragraph)}: {_TURNS[turn.kind]}, "
            f"{'for the better' if turn.better else 'for the worse'} for the protagonist, "
            f"size {turn.size} of {MAX_TURN_SIZE}"
            + ("; this is the main turn." if turn.main else ".")
        )
    return lines
