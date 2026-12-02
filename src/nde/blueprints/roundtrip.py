"""The round trip: compare a decoded story's blueprint with the blueprint it was decoded from.

Each decoded story is encoded again, and code compares the two blueprints by position:

- **Scene breaks:** each source scene break is matched if the new blueprint has a scene
  starting within `BREAK_TOLERANCE` of it.
- **Scene roles:** each source scene is matched if the new scene at its middle has the
  same role.
- **Climax and main reversal:** within `POINT_TOLERANCE`; a missing main reversal matches
  only a missing one.
- **Ending:** the same ending code.
- **Planted details:** each source plant and payoff is matched if a new detail is planted
  and paid off within `POINT_TOLERANCE` of them. Each new detail matches at most once.
- **Major reveals:** each source major reveal is matched if a new major reveal comes
  within `POINT_TOLERANCE`. Each new reveal matches at most once.

Viewpoint, protagonist change, character entries and the share of new scene breaks that
fall near a source break are reported but not required. That last measure was added after
the first round trip, which showed that matching source breaks alone rewards an encoding
that splits a story into many small scenes.
The pass criteria below were fixed before the first round trip, on 1 December 2026.
"""

from collections.abc import Callable, Sequence

from pydantic import BaseModel, ConfigDict

from nde.blueprints import codebook as cb
from nde.blueprints.blueprint import (
    Blueprint,
    EntryMarker,
    PayoffMarker,
    PlantMarker,
    RevealMarker,
)

# Registered before the first round trip, 1 December 2026. Positions are thousandths.
BREAK_TOLERANCE = 50
POINT_TOLERANCE = 100
MIN_BREAK_RECALL = 0.6
MIN_ROLE_MATCH = 0.6
MIN_DETAIL_RECALL = 0.5
MIN_MAJOR_REVEAL_RECALL = 0.5


class Tally(BaseModel):
    model_config = ConfigDict(extra="forbid")

    matched: int
    total: int

    @property
    def rate(self) -> float:
        return self.matched / self.total if self.total else 1.0

    def __str__(self) -> str:
        return f"{self.matched} of {self.total} ({self.rate:.0%})"


class Comparison(BaseModel):
    model_config = ConfigDict(extra="forbid")

    story: str
    breaks: Tally
    # Reported only: new scene breaks within BREAK_TOLERANCE of a source break.
    new_breaks: Tally
    roles: Tally
    climax: bool
    reversal: bool
    ending: bool
    details: Tally
    major_reveals: Tally
    viewpoint: bool
    changes: bool
    entries: Tally
    passed: bool
    failures: list[str]


def _greedy[T](wanted: Sequence[T], offered: Sequence[T], close: Callable[[T, T], bool]) -> int:
    """How many wanted items find a close offered item, each offered item used once."""
    free = list(offered)
    matched = 0
    for item in wanted:
        hit = next((o for o in free if close(item, o)), None)
        if hit is not None:
            free.remove(hit)
            matched += 1
    return matched


def _near(a: int | None, b: int | None, tolerance: int) -> bool:
    return a is not None and b is not None and abs(a - b) <= tolerance


def _details(blueprint: Blueprint) -> list[tuple[int, int]]:
    plants = {m.link: m.at for m in blueprint.markers if isinstance(m, PlantMarker)}
    return [(plants[m.link], m.at) for m in blueprint.markers if isinstance(m, PayoffMarker)]


def _major(blueprint: Blueprint) -> list[int]:
    return [m.at for m in blueprint.markers if isinstance(m, RevealMarker) and m.major]


def _entries(blueprint: Blueprint) -> dict[str, int]:
    found: dict[str, int] = {}
    for marker in blueprint.markers:
        if isinstance(marker, EntryMarker):
            found.setdefault(marker.who, marker.at)
    return found


def compare(source: Blueprint, new: Blueprint, story: str) -> Comparison:
    breaks = [s.start for s in source.scenes()[1:]]
    new_starts = [s.start for s in new.scenes()]
    break_hits = sum(any(abs(b - s) <= BREAK_TOLERANCE for s in new_starts) for b in breaks)
    new_hits = sum(any(abs(b - s) <= BREAK_TOLERANCE for b in breaks) for s in new_starts[1:])
    new_scenes = new.scenes()
    role_hits = sum(
        new_scenes[new.scene_at((s.start + s.end) // 2) - 1].role == s.role for s in source.scenes()
    )
    reversal = (
        source.point(cb.MAIN_REVERSAL) is None and new.point(cb.MAIN_REVERSAL) is None
    ) or _near(source.point(cb.MAIN_REVERSAL), new.point(cb.MAIN_REVERSAL), POINT_TOLERANCE)
    source_details = _details(source)
    detail_hits = _greedy(
        source_details,
        _details(new),
        lambda a, b: abs(a[0] - b[0]) <= POINT_TOLERANCE and abs(a[1] - b[1]) <= POINT_TOLERANCE,
    )
    source_major = _major(source)
    major_hits = _greedy(source_major, _major(new), lambda a, b: abs(a - b) <= POINT_TOLERANCE)
    entries, new_entries = _entries(source), _entries(new)
    entry_hits = sum(
        _near(at, new_entries.get(who), POINT_TOLERANCE) for who, at in entries.items()
    )
    breaks_t = Tally(matched=break_hits, total=len(breaks))
    roles_t = Tally(matched=role_hits, total=len(source.scenes()))
    climax = _near(source.point(cb.CLIMAX), new.point(cb.CLIMAX), POINT_TOLERANCE)
    ending = source.ending == new.ending
    details_t = Tally(matched=detail_hits, total=len(source_details))
    major_t = Tally(matched=major_hits, total=len(source_major))
    checks = (
        ("scene breaks", breaks_t.rate >= MIN_BREAK_RECALL),
        ("scene roles", roles_t.rate >= MIN_ROLE_MATCH),
        ("climax", climax),
        ("main reversal", reversal),
        ("ending", ending),
        ("planted details", details_t.rate >= MIN_DETAIL_RECALL),
        ("major reveals", major_t.rate >= MIN_MAJOR_REVEAL_RECALL),
    )
    failures = [name for name, ok in checks if not ok]
    return Comparison(
        story=story,
        breaks=breaks_t,
        new_breaks=Tally(matched=new_hits, total=len(new_starts) - 1),
        roles=roles_t,
        climax=climax,
        reversal=reversal,
        ending=ending,
        details=details_t,
        major_reveals=major_t,
        viewpoint=source.viewpoint == new.viewpoint,
        changes=source.changes == new.changes,
        entries=Tally(matched=entry_hits, total=len(entries)),
        passed=not failures,
        failures=failures,
    )


def report(source: Blueprint, comparisons: Sequence[Comparison]) -> str:
    def mark(ok: bool) -> str:
        return "yes" if ok else "no"

    lines = [
        f"# Round trip: {source.source}",
        "",
        f"Codebook {source.codebook}. Positions within {POINT_TOLERANCE} thousandths count "
        f"as matched; scene breaks within {BREAK_TOLERANCE}. Needed: scene breaks "
        f"{MIN_BREAK_RECALL:.0%}, scene roles {MIN_ROLE_MATCH:.0%}, planted details "
        f"{MIN_DETAIL_RECALL:.0%}, major reveals {MIN_MAJOR_REVEAL_RECALL:.0%}, and the "
        "climax, main reversal and ending.",
        "",
        "| Story | Scene breaks | New breaks near a source break | Scene roles | Climax | "
        "Main reversal | Ending | "
        "Planted details | Major reveals | Viewpoint | Change | Entries | Passed |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {c.story} | {c.breaks} | {c.new_breaks} | {c.roles} | {mark(c.climax)} | "
        f"{mark(c.reversal)} | "
        f"{mark(c.ending)} | {c.details} | {c.major_reveals} | {mark(c.viewpoint)} | "
        f"{mark(c.changes)} | {c.entries} | "
        f"{'yes' if c.passed else 'no: ' + ', '.join(c.failures)} |"
        for c in comparisons
    ]
    return "\n".join(lines) + "\n"
