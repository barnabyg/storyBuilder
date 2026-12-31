"""Paired Draft 2 and Draft 3 checks on the discovery pilot, with no model calls."""

from collections import Counter
from pathlib import Path
from statistics import mean, median

from nde.blueprints import draft
from nde.blueprints.discovery_report import Entry, exact, load
from nde.files import write_text_lf
from nde.patterns.structure import Positions

PILOT_SIZE = 50
REFERENCE_SIZE = 11
OLD_LIMIT = 4


def early(entry: Entry) -> draft.Reading:
    """Apply the historical first-half rule to both sets before comparing payoffs."""
    positions = Positions(entry.text)
    halfway = 0.5
    reading = entry.reading()
    pairs = [
        pair
        for p, pair in zip(entry.definition.payoffs, reading.details, strict=True)
        if positions.at(p.planted_paragraph) <= halfway
    ]
    return reading.model_copy(update={"details": pairs})


def metrics(a: Entry, b: Entry) -> dict[str, float]:
    if a.text != b.text:
        raise ValueError(f"Different source text for {a.source.id}")
    x, y = a.definition, b.definition
    scores = draft.agreement(early(a), early(b))
    return {
        "Same scene count": float(len(x.scenes) == len(y.scenes)),
        "Exact scene breaks": exact(
            [s.first_paragraph for s in x.scenes[1:]], [s.first_paragraph for s in y.scenes[1:]]
        ),
        "Nearby scene breaks": scores["scene breaks"],
        "Scene roles": scores["scene roles (six)"],
        "Exact climax": float(x.climax_paragraph == y.climax_paragraph),
        "Main turn location": scores["main turn"],
        "Reveal locations": scores["key reveals"],
        "First-half plant and payoff locations": scores["details"],
        "Ending outcome": scores["ending: outcome"],
    }


def disclosure(d: draft.DraftDefinitionV3) -> str:
    if d.inference_paragraph is None:
        return "neither cited"
    if d.twist_paragraph is None:
        return "inference only"
    if d.twist_paragraph == d.inference_paragraph:
        return "same paragraph"
    return "inference earlier"


def distribution(values: list[int]) -> str:
    return (
        f"{min(values)} to {max(values)}, median {median(values):g}, "
        f"{values.count(OLD_LIMIT)} at four, {sum(v > OLD_LIMIT for v in values)} above four"
    )


def report() -> str:
    old, baseline = load("local/discovery.yaml", True)
    new, revised = load("local/discovery-v3.yaml", True)
    if len(old) != PILOT_SIZE or old.keys() != new.keys():
        raise ValueError("Expected the same 50 discovery stories")
    paired = [metrics(old[i], new[i]) for i in old]
    categories: Counter[str] = Counter()
    rows: list[str] = []
    for key, entry in new.items():
        a, b = old[key].definition, entry.definition
        if not isinstance(b, draft.DraftDefinitionV3):
            raise ValueError(f"Expected Draft 3 for {key}")
        categories[disclosure(b)] += 1
        rows.append(
            f"| {key} | {len(a.scenes)} / {len(b.scenes)} | "
            f"{len(a.turns)} / {len(b.turns)} | {len(a.payoffs)} / {len(b.payoffs)} | "
            f"{len(early(entry).details)} | {b.inference_paragraph or '—'} | "
            f"{b.twist_paragraph or '—'} |"
        )
    lines = [
        "# Draft 3 paired pilot",
        "",
        f"**Draft 2** {baseline}",
        "",
        f"**Draft 3** {revised}",
        "",
        "## Counts across 50 stories",
        "",
        "| Field | Draft 2 | Draft 3 |",
        "| --- | --- | --- |",
    ]
    for field in ("scenes", "turns", "payoffs", "key_reveals"):
        cells = [
            distribution([len(getattr(e.definition, field)) for e in group.values()])
            for group in (old, new)
        ]
        lines.append(f"| {field.replace('_', ' ')} | " + " | ".join(cells) + " |")
    lines.extend(["", "## Draft 3 disclosure citations", ""])
    for label in ("inference earlier", "same paragraph", "inference only", "neither cited"):
        lines.append(f"- {label.capitalize()} — {categories[label]}")
    lines.extend(
        [
            "",
            "## Agreement on shared measurements",
            "",
            "The first column compares versions on all 50 stories. The remaining columns "
            "compare each version with saved Draft 2 readings on the same 11 stories. "
            "These are agreement scores, not accuracy. The references used the older instructions.",
            "",
            "Each story has equal weight. Nearby scene breaks allow five percentage points "
            "of story length. Other location measures allow ten. Empty lists on both sides agree. "
            "Plant timing uses only first-half setups in every reading. Timing matches can refer "
            "to different events. The original twist field has no direct counterpart.",
            "",
            "| Measure | Versions | Claude vs 2 | Claude vs 3 | OpenAI vs 2 | OpenAI vs 3 |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    columns = [paired]
    shared: set[str] | None = None
    for name in ("claude", "openai"):
        reference, _ = load(f"blueprints/format/draft2-{name}.yaml", False)
        if len(reference) != REFERENCE_SIZE or (shared is not None and shared != reference.keys()):
            raise ValueError("Expected the same 11 reference stories")
        shared = set(reference)
        columns.extend([metrics(group[i], reference[i]) for i in reference] for group in (old, new))
    for field in paired[0]:
        cells = [f"{mean(row[field] for row in column):.0%}" for column in columns]
        lines.append(f"| {field} | " + " | ".join(cells) + " |")
    lines.extend(
        [
            "",
            "## Story checks",
            "",
            "Counts show Draft 2 / Draft 3. Early pairs "
            "and disclosure paragraphs refer to Draft 3. A dash means no supporting citation.",
            "",
            "| Story | Scenes | Turns | Payoffs | Early pairs | Inference | Confirmation |",
            "| --- | --- | --- | --- | --- | --- | --- |",
            *rows,
        ]
    )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    write_text_lf(Path("runs/blueprints/discovery/draft3-evidence.md"), report())
