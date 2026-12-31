"""Offline replay of the 50-story discovery pilot from the repository root."""

import json
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from statistics import mean, median

from nde.blueprints import bulk, draft, study
from nde.files import write_text_lf
from nde.patterns import define
from nde.patterns.sources import PatternSource, read_manifest, story_paragraphs
from nde.patterns.structure import Positions
from nde.runs.prompts import load_template


@dataclass(frozen=True)
class Entry:
    source: PatternSource
    text: list[str]
    definition: draft.DraftDefinitionV2

    def reading(self) -> draft.Reading:
        return draft.read_draft(self.definition, self.text)


def load(config: str, local: bool) -> tuple[dict[str, Entry], str]:
    profile = define.load(Path("configs") / config)
    cfg = profile.config
    version = cfg.prompt.version
    root = profile.resolve(cfg.out_dir)
    manifest = read_manifest(profile.resolve(cfg.manifest))
    digest = ""
    if local:
        header = (root / "batch.json").read_bytes()
        saved = json.loads(header)
        template = load_template(profile.resolve(cfg.prompts_dir), cfg.prompt.template, version)
        for key, expected in bulk.offline_identity(cfg, template, manifest).items():
            if saved.get(key) != expected:
                raise ValueError(f"Batch {key} changed for {root}")
        digest = sha256(header).hexdigest()
    entries: dict[str, Entry] = {}
    for source in manifest.stories:
        folder = root / source.id
        text = story_paragraphs(source, profile.resolve(cfg.raw_dir))
        raw = json.loads((folder / define.DEFINITION).read_text(encoding="utf-8"))
        original = PatternSource.model_validate(raw.pop("source"))
        if original != source:
            raise ValueError(f"Source changed for {folder}")
        definition = draft.schema(version).model_validate(raw)
        if not isinstance(definition, draft.DraftDefinitionV2):
            raise ValueError("Discovery requires Draft 2 or later")
        entries[source.id] = Entry(source, text, definition)
        if local:
            bulk.verify_saved(folder, digest, text, version)
            calls = (folder / define.CALLS).read_text(encoding="utf-8").splitlines()
            if not calls or any(json.loads(line)["cached"] for line in calls):
                raise ValueError(f"Missing or cached calls in {folder}")
        else:
            draft.bounded(len(text), version).model_validate(raw)
    if not local:
        return entries, ""
    attempts = [
        json.loads(p.read_text(encoding="utf-8")) for p in (root / ".attempts").glob("*.json")
    ]
    if {a["story"] for a in attempts if a["error"] is None} != set(entries):
        raise ValueError(f"Incomplete attempt log in {root}")
    times = [float(a["seconds"]) for a in attempts]
    return entries, (
        f"{len(entries)} saved in {sum(times):.0f} active seconds "
        f"({3600 * len(entries) / sum(times):.1f}/hour, median attempt {median(times):.0f} s), "
        f"{sum(a['error'] is not None for a in attempts)} failed attempts, "
        f"{sum(a['repairs'] for a in attempts)} repairs, "
        f"{sum(a['completed_call_retries'] for a in attempts)} completed call retries."
    )


def exact(a: list[int], b: list[int]) -> float:
    """Same symmetric coverage as the study, requiring identical paragraphs."""
    if not a or not b:
        return float(not a and not b)
    matches = (Counter(a) & Counter(b)).total()
    return (matches / len(a) + matches / len(b)) / 2


def flags(entry: Entry) -> list[str]:
    d = entry.definition
    positions = Positions(entry.text)
    q = d.central_question
    issues: list[str] = []
    if d.ending.answered and q.answered_paragraph < q.raised_paragraph:
        issues.append("answer precedes question")
    if any(p.payoff_paragraph < p.planted_paragraph for p in d.payoffs):
        issues.append("payoff precedes plant")
    if d.ending.late_reveal != (d.twist_paragraph is not None):
        issues.append("twist and late reveal differ")
    last_fifth = 0.8
    if d.twist_paragraph and positions.at(d.twist_paragraph) < last_fifth:
        issues.append("twist paragraph starts before the last fifth")
    halfway = 0.5
    late = [
        str(p.planted_paragraph) for p in d.payoffs if positions.at(p.planted_paragraph) > halfway
    ]
    if late:
        issues.append("plant after halfway in paragraph(s) " + ", ".join(late))
    if not d.ending.answered:
        issues.append("open question, omit answer timing")
    if d.ending.outcome == "unclear":
        issues.append("unclear outcome")
    return issues


def compare(a: Entry, b: Entry) -> dict[str, float | None]:
    if a.text != b.text:
        raise ValueError(f"Different texts for {a.source.id}")
    x, y = a.definition, b.definition
    u, v = a.reading(), b.reading()
    legacy = u.disclosure is None and v.disclosure is None
    both = u.twist is not None and v.twist is not None
    return {
        "Identical definition": float(x == y),
        "Same scene count": float(len(x.scenes) == len(y.scenes)),
        "Exact breaks": exact(
            [s.first_paragraph for s in x.scenes[1:]], [s.first_paragraph for s in y.scenes[1:]]
        ),
        "Exact reveals": exact(
            [r.paragraph for r in x.key_reveals], [r.paragraph for r in y.key_reveals]
        ),
        "Exact climax": float(x.climax_paragraph == y.climax_paragraph),
        "Exact main turn": float(x.main_turn().paragraph == y.main_turn().paragraph)
        if x.turns and y.turns
        else None,
        "Exact question onset": float(
            x.central_question.raised_paragraph == y.central_question.raised_paragraph
        ),
        "Twist presence": float((u.twist is None) == (v.twist is None)) if legacy else None,
        "Twist timing when both present": draft.agreement(u, v)["twist"] if both else None,
        "Answer timing when both answered": draft.agreement(u, v)["question answered at"]
        if x.ending.answered and y.ending.answered
        else None,
    }


def sensitivity(pilot: dict[str, Entry], other: dict[str, Entry], name: str) -> list[str]:
    """Describe variation without treating the two comparisons as independent samples."""
    ids = sorted(other, key=lambda i: sum(len(p.split()) for p in pilot[i].text))
    scores = {i: draft.agreement(pilot[i].reading(), other[i].reading()) for i in ids}
    authors = {pilot[i].source.author for i in ids}
    lines = [
        f"### Pilot and {name}",
        "",
        f"Shortest five versus longest six by cleaned word count. Range after dropping "
        f"each of {len(authors)} authors in turn. These are descriptive checks.",
        "",
        "| Field | Short | Long | Omit one author |",
        "| --- | --- | --- | --- |",
    ]
    for key in (
        "scene breaks",
        "scene roles (six)",
        "key reveals",
        "details",
        "main turn",
        "climax",
        "ending: outcome",
    ):
        short = mean(scores[i][key] for i in ids[:5])
        long = mean(scores[i][key] for i in ids[5:])
        omitted = [
            mean(scores[i][key] for i in ids if pilot[i].source.author != a) for a in authors
        ]
        lines.append(
            f"| {key} | {short:.0%} | {long:.0%} | {min(omitted):.0%} to {max(omitted):.0%} |"
        )
    mismatches = [
        draft.agreement(pilot[i].reading(), other[j].reading())
        for i in ids
        for j in ids
        if pilot[i].source.author != other[j].source.author
    ]
    lines.extend(
        [
            "",
            f"Timing check against {len(mismatches)} ordered pairs of different "
            "stories by different authors. The same timing rules can match unrelated events. "
            "These pairs reuse stories and are descriptive only.",
            "",
            "| Field | Same story | Different stories |",
            "| --- | --- | --- |",
        ]
    )
    for key in ("scene breaks", "key reveals", "details", "main turn", "climax", "all turns"):
        same = mean(scores[i][key] for i in ids)
        other_mean = mean(row[key] for row in mismatches)
        lines.append(f"| {key} | {same:.0%} | {other_mean:.0%} |")
    return [*lines, ""]


def report() -> str:
    configs = {
        "Pilot": "local/discovery.yaml",
        "Repeat": "local/discovery-repeat.yaml",
        "Claude": "blueprints/format/draft2-claude.yaml",
        "OpenAI": "blueprints/format/draft2-openai.yaml",
    }
    sets: dict[str, dict[str, Entry]] = {}
    lines = ["# Discovery pilot evidence", ""]
    for name, path in configs.items():
        entries, summary = load(path, name in ("Pilot", "Repeat"))
        sets[name] = entries
        if summary:
            lines.extend([f"**{name}** {summary}", ""])
    pilot_size, comparison_size = 50, 11
    pilot = sets["Pilot"]
    selection_limit = 4
    definitions = [e.definition for e in pilot.values()]
    twists = sum(d.twist_paragraph is not None for d in definitions)
    turns = sum(len(d.turns) == selection_limit for d in definitions)
    payoffs = sum(len(d.payoffs) == selection_limit for d in definitions)
    lines.extend(
        [
            "## Selection limits",
            "",
            f"Four turns in {turns}/{len(pilot)} stories. "
            f"Four payoffs in {payoffs}/{len(pilot)}. "
            f"Twist recorded in {twists}/{len(pilot)}.",
            "",
        ]
    )
    ids = sorted(sets["Repeat"])
    if (
        len(pilot) != pilot_size
        or len(ids) != comparison_size
        or not set(ids) <= pilot.keys()
        or any(sorted(sets[n]) != ids for n in ("Claude", "OpenAI"))
    ):
        raise ValueError("Expected 50 pilot stories and the same 11 comparison stories")
    pairs = [("Pilot", n) for n in ("Repeat", "Claude", "OpenAI")] + [("Claude", "OpenAI")]
    scores = [[compare(sets[a][i], sets[b][i]) for i in ids] for a, b in pairs]
    lines.extend(
        [
            "## Sensitivity to exact paragraph matching",
            "",
            "Cells show mean agreement and eligible story count. Two empty lists agree. "
            "Conditional timing rows retain the usual ten percentage point tolerance.",
            "",
            "| Measure | " + " | ".join(f"{a} / {b}" for a, b in pairs) + " |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for key in scores[0][0]:
        cells: list[str] = []
        for column in scores:
            values = [v for row in column if (v := row[key]) is not None]
            cells.append(f"{mean(values):.0%} ({len(values)})" if values else "unknown")
        lines.append(f"| {key} | " + " | ".join(cells) + " |")
    issues = [f"- {i} — {reason}" for i, e in pilot.items() for reason in flags(e)]
    lines.extend(["", "## Pilot consistency flags", "", *(issues or ["None detected."]), ""])
    lines.extend(["## Sensitivity to sample composition", ""])
    for name in ("Claude", "OpenAI"):
        lines.extend(sensitivity(pilot, sets[name], name))
    readings = {n: {i: e.reading() for i, e in group.items()} for n, group in sets.items()}
    return (
        "\n".join(lines)
        + "\n"
        + study.report(readings, pairs).replace(
            "# Blueprint format study: agreement between encodings", "## Standard agreement"
        )
    )


if __name__ == "__main__":
    write_text_lf(Path("runs/blueprints/discovery/evidence.md"), report())
