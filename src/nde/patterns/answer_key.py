"""Checking structural definitions against the owner's approved breakdowns.

The owner reviewed and approved full breakdowns of three stories on 27 October 2026
(`docs/evidence/g-schema-2026-10-27/evidence.zip`). The model maps those three stories
again from scratch, and code compares its definitions with the approved breakdowns on
what the two formats share, as positions in the story:

- **Scene breaks:** each approved scene break is matched if a defined scene starts
  within `BREAK_TOLERANCE` of it.
- **Character entries:** each approved character is matched if a defined character of
  the same name first appears inside the approved scene where they first appear.
- **Setups, payoffs and reveals:** each approved setup is matched if a defined setup is
  planted in its scene and paid off in its payoff scene, and each approved reveal if a
  defined reveal comes out in its scene. Each defined item matches at most once.

The pass criteria below were fixed before the check first ran.
"""

import json
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict

from nde.patterns.structure import Positions, StructuralDefinition

EVIDENCE = Path(__file__).resolve().parents[3] / "docs/evidence/g-schema-2026-10-27/evidence.zip"
# Registered before the first run, 1 December 2026.
BREAK_TOLERANCE = 0.05
SPAN_SLACK = 0.03
MIN_BREAK_RECALL = 0.6
MIN_ENTRY_MATCH = 0.7
MIN_LINK_RECALL = 0.5


@dataclass(frozen=True)
class KeyStory:
    id: str
    title: str
    author: str
    paragraphs: list[str]
    # Where each paragraph starts in the approved plan's source text.
    starts: list[int]
    plan: dict[str, Any]


def _paragraphs(text: str) -> tuple[list[str], list[int]]:
    paragraphs: list[str] = []
    starts: list[int] = []
    offset = 0
    for block in text.split("\n\n"):
        if block.strip():
            lead = len(block) - len(block.lstrip())
            paragraphs.append(block.strip())
            starts.append(offset + lead)
        offset += len(block) + 2
    return paragraphs, starts


def load_key(path: Path = EVIDENCE) -> list[KeyStory]:
    """The three approved breakdowns, each at the revision the owner approved."""
    with zipfile.ZipFile(path) as archive:
        name = next(n for n in archive.namelist() if n.endswith("inputs.json"))
        inputs = json.loads(archive.read(name))
    stories: list[KeyStory] = []
    for story in inputs["stories"]:
        files = story["annotation"]["files"]
        session = json.loads(story["annotation"]["session"])
        [review] = [r for r in session["owner_reviews"] if r.get("accepted", True)][-1:]
        plan = json.loads(files[f"revisions/{int(review['revision']):04d}/submitted.json"])
        paragraphs, starts = _paragraphs(plan["sources"][0]["text"])
        provenance = story["provenance"]
        stories.append(
            KeyStory(
                provenance["id"],
                provenance["title"],
                provenance["author"],
                paragraphs,
                starts,
                plan,
            )
        )
    return stories


class Tally(BaseModel):
    model_config = ConfigDict(extra="forbid")

    matched: int = 0
    total: int = 0

    @property
    def rate(self) -> float:
        return self.matched / self.total if self.total else 1.0


class StoryCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    story: str
    breaks: Tally
    entries: Tally
    links: Tally
    notes: list[str]


@dataclass
class _Spans:
    """Approved scenes as (start, end) shares of the story."""

    story: KeyStory
    positions: Positions
    by_scene: dict[str, tuple[float, float]] = field(default_factory=dict[str, tuple[float, float]])

    def share(self, char: int) -> float:
        index = max(i for i, start in enumerate(self.story.starts) if start <= char)
        return self.positions.at(index + 1)

    def build(self) -> "_Spans":
        for scene in self.story.plan["scenes"]:
            spans: list[dict[str, int]] = scene.get("evidence") or []
            if not spans:
                continue
            start = self.share(min(span["start"] for span in spans))
            end_char = max(span["end"] for span in spans)
            later = [s for s in self.story.starts if s >= end_char]
            end = self.share(later[0]) if later else 1.0
            self.by_scene[scene["id"]] = (start, max(end, start))
        return self

    def inside(self, scene_id: str | None, share: float) -> bool:
        if scene_id is None or scene_id not in self.by_scene:
            return False
        start, end = self.by_scene[scene_id]
        return start - SPAN_SLACK <= share <= end + SPAN_SLACK


def _same_name(approved: str, defined: str) -> bool:
    a = {w.strip(".,()").casefold() for w in approved.split()}
    b = {w.strip(".,()").casefold() for w in defined.split()}
    return bool(a & b - {"the", "mr", "mrs", "miss", "of"})


def check(story: KeyStory, definition: StructuralDefinition) -> StoryCheck:
    positions = Positions(story.paragraphs)
    spans = _Spans(story, positions).build()
    notes: list[str] = []
    approved_breaks = sorted({start for start, _ in spans.by_scene.values() if start > 0})
    defined_breaks = [positions.at(scene.first_paragraph) for scene in definition.scenes[1:]]
    breaks = Tally(
        matched=sum(
            any(abs(b - d) <= BREAK_TOLERANCE for d in defined_breaks) for b in approved_breaks
        ),
        total=len(approved_breaks),
    )
    entries = Tally()
    for character in story.plan["characters"]:
        scenes = [s["id"] for s in story.plan["scenes"] if character["id"] in s["character_ids"]]
        first = min(
            (s for s in scenes if s in spans.by_scene),
            key=lambda s: spans.by_scene[s][0],
            default=None,
        )
        if first is None:
            continue
        found = [c for c in definition.characters if _same_name(character["name"], c.name)]
        ok = any(spans.inside(first, positions.at(c.first_paragraph)) for c in found)
        entries = Tally(matched=entries.matched + ok, total=entries.total + 1)
        if not ok:
            notes.append(f"entry not matched: {character['name']}")
    links = _links(story, definition, spans, notes)
    return StoryCheck(story=story.id, breaks=breaks, entries=entries, links=links, notes=notes)


def _links(
    story: KeyStory, definition: StructuralDefinition, spans: _Spans, notes: list[str]
) -> Tally:
    positions = spans.positions
    setups = {s["id"]: s for s in story.plan["setups"]}
    unused_setups = list(definition.setups)
    unused_reveals = list(definition.reveals)
    matched = total = 0
    for link in story.plan["payoff_links"]:
        setup = setups.get(link.get("setup_id", ""))
        if setup is None:
            continue
        total += 1
        hit = next(
            (
                d
                for d in unused_setups
                if spans.inside(setup.get("scene_id"), positions.at(d.planted_paragraph))
                and spans.inside(link.get("payoff_scene_id"), positions.at(d.payoff_paragraph))
            ),
            None,
        )
        if hit is not None:
            unused_setups.remove(hit)
            matched += 1
        else:
            notes.append(f"setup not matched: {setup.get('description', setup['id'])[:80]}")
    for link in story.plan["reveal_links"]:
        total += 1
        hit = next(
            (
                r
                for r in unused_reveals
                if spans.inside(link.get("scene_id"), positions.at(r.paragraph))
            ),
            None,
        )
        if hit is not None:
            unused_reveals.remove(hit)
            matched += 1
        else:
            notes.append(f"reveal not matched: {link['id']}")
    return Tally(matched=matched, total=total)


class KeyResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stories: list[StoryCheck]
    breaks: Tally
    entries: Tally
    links: Tally
    passed: bool
    criteria: dict[str, float]


def decide(checks: Sequence[StoryCheck]) -> KeyResult:
    def pooled(name: str) -> Tally:
        tallies = [getattr(c, name) for c in checks]
        return Tally(matched=sum(t.matched for t in tallies), total=sum(t.total for t in tallies))

    breaks, entries, links = pooled("breaks"), pooled("entries"), pooled("links")
    return KeyResult(
        stories=list(checks),
        breaks=breaks,
        entries=entries,
        links=links,
        passed=breaks.rate >= MIN_BREAK_RECALL
        and entries.rate >= MIN_ENTRY_MATCH
        and links.rate >= MIN_LINK_RECALL,
        criteria={
            "break_tolerance": BREAK_TOLERANCE,
            "span_slack": SPAN_SLACK,
            "min_break_recall": MIN_BREAK_RECALL,
            "min_entry_match": MIN_ENTRY_MATCH,
            "min_link_recall": MIN_LINK_RECALL,
        },
    )


def report(result: KeyResult) -> str:
    def row(name: str, tally: Tally, need: float) -> str:
        return f"| {name} | {tally.matched} of {tally.total} ({tally.rate:.0%}) | {need:.0%} |"

    lines = [
        "# Structural definitions against the owner's approved breakdowns",
        "",
        f"**{'Passed' if result.passed else 'Did not pass'}.** Pooled over the three stories:",
        "",
        "| Measure | Matched | Needed |",
        "| --- | --- | --- |",
        row("Scene breaks", result.breaks, MIN_BREAK_RECALL),
        row("Character entries", result.entries, MIN_ENTRY_MATCH),
        row("Setups, payoffs and reveals", result.links, MIN_LINK_RECALL),
        "",
    ]
    for story in result.stories:
        lines += [
            f"## {story.story}",
            "",
            f"Scene breaks {story.breaks.matched}/{story.breaks.total}, entries "
            f"{story.entries.matched}/{story.entries.total}, links "
            f"{story.links.matched}/{story.links.total}.",
            "",
            *(f"- {note}" for note in story.notes),
            "",
        ]
    return "\n".join(lines)
