"""The rulebook: what the structural definitions have in common, counted in code.

Each story's definition becomes a set of measures, every position a share of the
story's length so long and short stories compare. The rulebook then states, for each
measure, the range that most stories fall in and how many do, or how many stories
share a feature. A model may add observations the measures do not capture; those are
kept apart, marked as the model's own reading, and never used to check a structure.
"""

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import median

from pydantic import BaseModel, ConfigDict, Field

from nde.files import write_text_lf
from nde.patterns.structure import Positions, Scene, StructuralDefinition

# A range rule covers the stories between these percentiles of the measure.
LOW_PERCENTILE, HIGH_PERCENTILE = 0.1, 0.9
# A feature becomes a rule when at least this share of stories has it.
FEATURE_SHARE = 0.6
# The last fifth of a story, and an aftermath no longer than a fifth.
FIFTH = 0.2


class Measures(BaseModel):
    """One story's structure, as numbers and categories a rule can count."""

    model_config = ConfigDict(extra="forbid")

    story: str
    words: int
    scenes: int
    scenes_per_1000_words: float
    first_turn: float | None = Field(description="where the first non-setup scene starts")
    has_reversal: bool
    reversal: float | None
    climax: float
    after_climax: float
    opening_tension: int
    final_tension: int
    peak_tension: int
    peak: float = Field(description="the middle of the last scene at peak tension")
    releases_before_peak: int
    characters: int
    last_entry: float
    reveals: int
    withheld_reveals: int
    late_major_reveal: bool = Field(description="a major reveal in the last fifth")
    setups: int
    setups_per_1000_words: float
    setup_distance: float | None = Field(description="median plant-to-payoff distance")
    time_jumps: int
    ending: str
    viewpoint: str
    protagonist_changes: bool
    opens_with: str
    closes_with: str


def _middle(scenes: Sequence[Scene], index: int, positions: Positions) -> float:
    start = positions.at(scenes[index].first_paragraph)
    end = positions.at(scenes[index + 1].first_paragraph) if index + 1 < len(scenes) else 1.0
    return (start + end) / 2


def measure(story: str, definition: StructuralDefinition, paragraphs: Sequence[str]) -> Measures:
    positions = Positions(paragraphs)
    scenes = definition.scenes
    peak_tension = max(scene.tension_end for scene in scenes)
    peak_index = max(i for i, scene in enumerate(scenes) if scene.tension_end == peak_tension)
    releases = 0
    previous_end: int | None = None
    for scene in scenes[:peak_index]:
        if scene.tension_end < scene.tension_start or (
            previous_end is not None and scene.tension_start < previous_end
        ):
            releases += 1
        previous_end = scene.tension_end
    first_turn = next(
        (positions.at(s.first_paragraph) for s in scenes if s.function != "setup"), None
    )
    reversal = (
        None
        if definition.main_reversal_paragraph is None
        else positions.at(definition.main_reversal_paragraph)
    )
    climax = positions.at(definition.climax_paragraph)
    major = [positions.at(r.paragraph) for r in definition.reveals if r.major]
    distances = [
        positions.at(s.payoff_paragraph) - positions.at(s.planted_paragraph)
        for s in definition.setups
    ]
    return Measures(
        story=story,
        words=positions.total,
        scenes=len(scenes),
        scenes_per_1000_words=round(1000 * len(scenes) / positions.total, 2),
        first_turn=first_turn,
        has_reversal=reversal is not None,
        reversal=reversal,
        climax=climax,
        after_climax=1 - climax,
        opening_tension=scenes[0].tension_start,
        final_tension=scenes[-1].tension_end,
        peak_tension=peak_tension,
        peak=_middle(scenes, peak_index, positions),
        releases_before_peak=releases,
        characters=len(definition.characters),
        last_entry=max((positions.at(c.first_paragraph) for c in definition.characters), default=0),
        reveals=len(definition.reveals),
        withheld_reveals=sum(r.withheld for r in definition.reveals),
        late_major_reveal=any(share >= 1 - FIFTH for share in major),
        setups=len(definition.setups),
        setups_per_1000_words=round(1000 * len(definition.setups) / positions.total, 2),
        setup_distance=median(distances) if distances else None,
        time_jumps=sum(s.time_jump_before != "none" for s in scenes),
        ending=definition.ending,
        viewpoint=definition.viewpoint,
        protagonist_changes=definition.protagonist_changes,
        opens_with=scenes[0].function,
        closes_with=scenes[-1].function,
    )


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    statement: str
    kind: str
    follow: int
    of: int
    # For range rules: the bounds a new structure is checked against.
    low: float | None = None
    high: float | None = None
    checked: bool = False


def _percentile(values: Sequence[float], share: float) -> float:
    ordered = sorted(values)
    position = share * (len(ordered) - 1)
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


@dataclass(frozen=True)
class RangeSpec:
    id: str
    get: Callable[[Measures], float | None]
    describe: Callable[[float, float], str]
    checked: bool = True
    whole: bool = False


def _pct(value: float) -> str:
    return f"{round(100 * value)}%"


RANGES: tuple[RangeSpec, ...] = (
    RangeSpec(
        "first_turn",
        lambda m: m.first_turn,
        lambda a, b: (
            f"The setup gives way to the first turn between {_pct(a)} and {_pct(b)} "
            "of the way through."
        ),
    ),
    RangeSpec(
        "reversal",
        lambda m: m.reversal,
        lambda a, b: f"The main reversal comes between {_pct(a)} and {_pct(b)} of the way through.",
    ),
    RangeSpec(
        "climax",
        lambda m: m.climax,
        lambda a, b: f"The climax comes between {_pct(a)} and {_pct(b)} of the way through.",
    ),
    RangeSpec(
        "peak",
        lambda m: m.peak,
        lambda a, b: f"Tension peaks between {_pct(a)} and {_pct(b)} of the way through.",
    ),
    RangeSpec(
        "releases_before_peak",
        lambda m: m.releases_before_peak,
        lambda a, b: f"Tension eases {a:.0f} to {b:.0f} times before it peaks.",
        whole=True,
    ),
    RangeSpec(
        "last_entry",
        lambda m: m.last_entry,
        lambda a, b: (
            f"The last new character enters between {_pct(a)} and {_pct(b)} of the way through."
        ),
    ),
    RangeSpec(
        "setup_distance",
        lambda m: m.setup_distance,
        lambda a, b: (
            f"A planted detail pays off {_pct(a)} to {_pct(b)} of the story's length later."
        ),
    ),
    RangeSpec(
        "scenes_per_1000_words",
        lambda m: m.scenes_per_1000_words,
        lambda a, b: f"There are {a:.1f} to {b:.1f} scenes per 1,000 words.",
        checked=False,
    ),
    RangeSpec(
        "setups_per_1000_words",
        lambda m: m.setups_per_1000_words,
        lambda a, b: (
            f"The story plants {a:.1f} to {b:.1f} details per 1,000 words that pay off later."
        ),
    ),
    RangeSpec(
        "final_tension",
        lambda m: m.final_tension,
        lambda a, b: f"Tension ends between {a:.0f} and {b:.0f} on a scale of 0 to 4.",
        whole=True,
        checked=False,
    ),
)


def _range_rule(spec: RangeSpec, measures: Sequence[Measures]) -> Rule | None:
    values = [v for m in measures if (v := spec.get(m)) is not None]
    if not values:
        return None
    low, high = _percentile(values, LOW_PERCENTILE), _percentile(values, HIGH_PERCENTILE)
    if spec.whole:
        low, high = float(round(low)), float(round(high))
    follow = sum(low <= v <= high for v in values)
    return Rule(
        id=spec.id,
        statement=spec.describe(low, high),
        kind="range",
        follow=follow,
        of=len(values),
        low=round(low, 3),
        high=round(high, 3),
        checked=spec.checked,
    )


FEATURES: tuple[tuple[str, Callable[[Measures], bool], str], ...] = (
    (
        "has_reversal",
        lambda m: m.has_reversal,
        "The story has a main reversal of fortune or understanding.",
    ),
    ("late_major_reveal", lambda m: m.late_major_reveal, "A major reveal comes in the last fifth."),
    (
        "withheld",
        lambda m: m.withheld_reveals > 0,
        "The story deliberately holds back at least one fact.",
    ),
    (
        "protagonist_changes",
        lambda m: m.protagonist_changes,
        "The protagonist is changed by the end.",
    ),
    ("opens_with_setup", lambda m: m.opens_with == "setup", "The story opens with a setup scene."),
    ("calm_opening", lambda m: m.opening_tension <= 1, "The story opens calm, at tension 0 or 1."),
    (
        "short_aftermath",
        lambda m: m.after_climax <= FIFTH,
        "No more than a fifth of the story follows the climax.",
    ),
    ("time_jump", lambda m: m.time_jumps > 0, "The story skips story time at least once."),
)


def _categories(name: str, values: Sequence[str]) -> list[Rule]:
    counts = {value: values.count(value) for value in sorted(set(values))}
    return [
        Rule(
            id=f"{name}:{value}",
            statement=f"{name.capitalize()}: {value.replace('_', ' ')}.",
            kind="category",
            follow=count,
            of=len(values),
        )
        for value, count in sorted(counts.items(), key=lambda item: -item[1])
    ]


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule: str = Field(min_length=1, description="a structural rule, in one plain sentence")
    stories: list[str] = Field(description="the ids of the stories that follow it")


class Observations(BaseModel):
    model_config = ConfigDict(extra="forbid")

    observations: list[Observation] = Field(min_length=1, max_length=12)


class Rulebook(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stories: list[str]
    rules: list[Rule]
    observations: list[Rule] = Field(default_factory=list[Rule])
    measures: list[Measures]

    def checked(self) -> list[Rule]:
        return [rule for rule in self.rules if rule.checked]


def build(measures: Sequence[Measures]) -> Rulebook:
    rules = [rule for spec in RANGES if (rule := _range_rule(spec, measures)) is not None]
    total = len(measures)
    for rule_id, test, statement in FEATURES:
        follow = sum(test(m) for m in measures)
        rules.append(
            Rule(
                id=rule_id,
                statement=statement,
                kind="feature" if follow >= FEATURE_SHARE * total else "minority",
                follow=follow,
                of=total,
            )
        )
    rules += _categories("ending", [m.ending for m in measures])
    rules += _categories("viewpoint", [m.viewpoint for m in measures])
    return Rulebook(stories=[m.story for m in measures], rules=rules, measures=list(measures))


def with_observations(rulebook: Rulebook, found: Observations) -> Rulebook:
    known = set(rulebook.stories)
    observed = [
        Rule(
            id=f"observed-{number}",
            statement=item.rule,
            kind="observed",
            follow=len(set(item.stories) & known),
            of=len(known),
        )
        for number, item in enumerate(found.observations, 1)
    ]
    return rulebook.model_copy(update={"observations": observed})


def render(rulebook: Rulebook) -> str:
    """The rulebook in plain words, the most common patterns first."""
    total = len(rulebook.stories)

    def line(rule: Rule) -> str:
        return f"- {rule.statement} ({rule.follow} of {rule.of} stories)"

    measured = [r for r in rulebook.rules if r.kind in {"range", "feature"}]
    lines = [
        f"# Structural rulebook from {total} well-regarded short stories",
        "",
        "## Measured in code",
        "",
        *(line(rule) for rule in sorted(measured, key=lambda r: -r.follow / r.of)),
        "",
        "## Less common features",
        "",
        *(line(rule) for rule in rulebook.rules if rule.kind == "minority"),
        "",
        "## Endings and viewpoints",
        "",
        *(line(rule) for rule in rulebook.rules if rule.kind == "category"),
    ]
    if rulebook.observations:
        lines += [
            "",
            "## Observed by the model (not checked by code)",
            "",
            *(line(rule) for rule in rulebook.observations),
        ]
    return "\n".join(lines) + "\n"


def compact(definitions: dict[str, StructuralDefinition], measures: Sequence[Measures]) -> str:
    """Every definition in a short form, for the model that looks for observations."""
    blocks: list[str] = []
    by_story = {m.story: m for m in measures}
    for story, definition in definitions.items():
        m = by_story[story]
        scenes = "; ".join(
            f"{s.function} {s.tension_start}->{s.tension_end}: {s.summary}"
            for s in definition.scenes
        )
        blocks.append(
            f"{story} ({m.words} words, ending {m.ending}, viewpoint {m.viewpoint}, "
            f"climax at {_pct(m.climax)}): question: {definition.central_question} "
            f"Scenes: {scenes}"
        )
    return "\n\n".join(blocks)


def save(rulebook: Rulebook, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    write_text_lf(
        out / "rulebook.json", json.dumps(rulebook.model_dump(mode="json"), indent=2) + "\n"
    )
    write_text_lf(out / "rulebook.md", render(rulebook))


def load(path: Path) -> Rulebook:
    return Rulebook.model_validate_json(path.read_text(encoding="utf-8"))
