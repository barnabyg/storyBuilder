"""The AI reviewer: a judge panel, and the checks that decide whether to trust it.

Stage 1b of docs/original-intent-plan.md. The owner decided on 29 November 2026
that AI judges, not the owner, review the stories. Before any verdict counts, the
panel must prefer the undamaged story of planted-damage pairs, whose answer is
known, and judge consistently in both orders.

The owner then chose one judge, a newer OpenAI model than the writer. With one judge,
the panel is that judge.

**Panel rule.** For one pair, the panel prefers a story only when every judge on
it prefers that story in both orders. Anything else, including a missing or
invalid verdict, is no preference: a tie.

Commands:

- `nde review damage-batch`: pairs a planted-damage run's undamaged stories with
  each damaged condition into one batch for the judges. No person reads it.
- `nde review damage-report`: how often the panel and each judge prefer the
  undamaged story, by kind of damage, and each judge's position consistency.
- `nde review agreement`: how often the panel's verdicts match the owner's
  recorded coherence scores in a closed batch. For information only.
- `nde review compare`: each version's wins under the panel rule, and the ties, in
  an ordinary two-condition batch that no person reads.
"""

import argparse
import json
import random
import secrets
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from nde.eval.batch import (
    DEFAULT_BATCHES_DIR,
    KEY,
    SEALED,
    BatchError,
    Key,
    SealedPair,
    ShownPair,
    Side,
    Source,
    StorySource,
    View,
    batch_dir,
    generators_of,
    read_judgements,
    read_key,
    read_view,
    stories_by_pair,
    write_batch,
)
from nde.eval.judges import ORDERS, JudgeRecord, read_records
from nde.files import write_text_lf
from nde.runs.config import ConfigError
from nde.stories.protocol import file_checksum, load_protocol, repo_root, require_committed

# The pass thresholds the plan registers for the reviewer (Stage 1b).
DETECTION_THRESHOLD = 0.9
CONSISTENCY_THRESHOLD = 0.9
COHERENCE = "coherence"
REPORT = "review-report.md"
JUDGE_HELP = "count only this judge, as PROVIDER/MODEL; repeat for more (default: all)"
RESULT = "review-result.json"


def _latest(records: Sequence[JudgeRecord]) -> dict[tuple[str, int, str], JudgeRecord]:
    """The latest pairwise record per judge, pair and order; later judge runs win."""
    latest: dict[tuple[str, int, str], JudgeRecord] = {}
    for record in records:
        if record.mode == "pairwise" and record.order is not None:
            latest[record.judge, record.pair, record.order] = record
    return latest


type Answer = Side | Literal["equal"]


def _answer(record: JudgeRecord | None) -> Answer | None:
    """One order's answer: a side, "equal", or None if missing or invalid."""
    if record is None or record.error is not None:
        return None
    if record.equal:
        return "equal"
    return record.preferred


def _answers(
    latest: dict[tuple[str, int, str], JudgeRecord], judge: str, pair: int
) -> list[Answer | None]:
    return [_answer(latest.get((judge, pair, order))) for order in ORDERS]


def consistent(latest: dict[tuple[str, int, str], JudgeRecord], judge: str, pair: int) -> bool:
    """Whether a judge gave valid answers in both orders and they agree, "equal" included."""
    answers = _answers(latest, judge, pair)
    return None not in answers and len(set(answers)) == 1


def judge_preference(
    latest: dict[tuple[str, int, str], JudgeRecord], judge: str, pair: int
) -> Side | None:
    """The story one judge prefers in both orders; None if it finds them equal, flips or fails."""
    answer = _answers(latest, judge, pair)[0]
    if not consistent(latest, judge, pair) or answer is None or answer == "equal":
        return None
    return answer


def panel_preference(
    latest: dict[tuple[str, int, str], JudgeRecord], judges: Sequence[str], pair: int
) -> Side | None:
    """The story every judge prefers in both orders; None is a tie."""
    picks: set[Side | None] = {judge_preference(latest, judge, pair) for judge in judges}
    if len(picks) != 1:
        return None
    [pick] = picks
    return pick


@dataclass(frozen=True)
class DamageRun:
    """A planted-damage run: its undamaged condition and the damaged ones."""

    run_dir: Path
    intact: str
    damaged: tuple[str, ...]


def build_damage_batch(
    batches_dir: Path, name: str, source: DamageRun, *, seed: int | None = None
) -> Path:
    """One batch pairing each damaged condition's stories with the undamaged ones."""
    run_dir, intact, damaged = source.run_dir, source.intact, source.damaged
    path = batches_dir / name
    if path.exists():
        raise BatchError(f"batch {name!r} already exists at {path}")
    if not damaged or intact in damaged:
        raise BatchError("give one or more damaged conditions, other than the undamaged one")
    seed = secrets.randbits(32) if seed is None else seed
    rng = random.Random(seed)  # noqa: S311 - shuffling the shown order, not cryptography
    run = str(run_dir.resolve())
    good = stories_by_pair(Source(run_dir, intact))
    origins = [StorySource(run=run, condition=intact, story="")]
    entries: list[tuple[str, int, StorySource, StorySource]] = []
    for condition in damaged:
        bad = stories_by_pair(Source(run_dir, condition))
        origins.append(StorySource(run=run, condition=condition, story=""))
        for brief, repetition in sorted(good.keys() & bad.keys()):
            entries.append(
                (
                    brief,
                    repetition,
                    StorySource(run=run, condition=intact, story=good[brief, repetition]),
                    StorySource(run=run, condition=condition, story=bad[brief, repetition]),
                )
            )
    if not entries:
        raise BatchError("the damaged conditions share no brief and repetition with the others")
    rng.shuffle(entries)
    sealed: list[SealedPair] = []
    shown: list[ShownPair] = []
    for brief, repetition, first, second in entries:
        sides = [first, second]
        rng.shuffle(sides)
        sealed.append(SealedPair(brief=brief, repetition=repetition, a=sides[0], b=sides[1]))
        shown.append(
            ShownPair(
                a=(Path(sides[0].run) / sides[0].story).read_text(encoding="utf-8"),
                b=(Path(sides[1].run) / sides[1].story).read_text(encoding="utf-8"),
            )
        )
    key = Key(
        created_at=datetime.now(UTC).isoformat(),
        seed=seed,
        sources=origins,
        pairs=sealed,
        generators=generators_of([Source(run_dir, intact)]),
    )
    write_batch(path, View(pairs=shown), key)
    return path


def _unsealed_key(batch: Path) -> Key:
    """The key of a machine-only batch, which has no reader to keep blind."""
    return Key.model_validate_json((batch / SEALED / KEY).read_text(encoding="utf-8"))


class Tally(BaseModel):
    """How many of `total` pairs went the expected way."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    hits: int = 0
    total: int = 0

    def add(self, *, hit: bool) -> "Tally":
        return Tally(hits=self.hits + hit, total=self.total + 1)

    @property
    def rate(self) -> float:
        return self.hits / self.total if self.total else 0.0

    def show(self) -> str:
        return f"{self.hits} of {self.total} ({self.rate:.0%})" if self.total else "-"


class DamageResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch: str
    judges: list[str]
    panel: Tally
    by_kind: dict[str, Tally]
    by_judge: dict[str, Tally]
    position_consistency: dict[str, Tally]
    detection_threshold: float = DETECTION_THRESHOLD
    consistency_threshold: float = CONSISTENCY_THRESHOLD

    @property
    def passed(self) -> bool:
        return self.panel.rate >= self.detection_threshold and all(
            tally.rate >= self.consistency_threshold for tally in self.position_consistency.values()
        )


class AgreementRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pair: int
    owner: Side | None
    panel: Side | None


class AgreementResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch: str
    judges: list[str]
    pairs: list[AgreementRow]
    panel: Tally
    by_judge: dict[str, Tally]
    note: str = (
        "For information only: the owner's scores in these batches were swayed by reading "
        "order, and the owner no longer reviews stories."
    )


def _judges(records: Sequence[JudgeRecord], chosen: Sequence[str] = ()) -> list[str]:
    """The judges to count: those named in `chosen`, or every judge with a verdict."""
    found = sorted({record.judge for record in records if record.mode == "pairwise"})
    if not chosen:
        return found
    missing = sorted(set(chosen) - set(found))
    if missing:
        raise BatchError(f"no verdicts in this batch from {', '.join(missing)}")
    return sorted(set(chosen))


def damage_result(batch: Path, intact: str, chosen: Sequence[str] = ()) -> DamageResult:
    """How often the panel and each judge prefer the undamaged story, and consistency."""
    key = _unsealed_key(batch)
    records = read_records(batch)
    judges = _judges(records, chosen)
    if not judges:
        raise BatchError(f"batch {batch.name!r} has no pairwise judge verdicts yet")
    latest = _latest(records)
    panel = Tally()
    by_kind: dict[str, Tally] = {}
    by_judge = {judge: Tally() for judge in judges}
    consistency = {judge: Tally() for judge in judges}
    for number, pair in enumerate(key.pairs, 1):
        good: Side = "A" if pair.a.condition == intact else "B"
        kind = pair.b.condition if good == "A" else pair.a.condition
        hit = panel_preference(latest, judges, number) == good
        panel = panel.add(hit=hit)
        by_kind[kind] = by_kind.get(kind, Tally()).add(hit=hit)
        for judge in judges:
            by_judge[judge] = by_judge[judge].add(
                hit=judge_preference(latest, judge, number) == good
            )
            consistency[judge] = consistency[judge].add(hit=consistent(latest, judge, number))
    return DamageResult(
        batch=batch.name,
        judges=judges,
        panel=panel,
        by_kind=dict(sorted(by_kind.items())),
        by_judge=by_judge,
        position_consistency=consistency,
    )


def damage_report(result: DamageResult) -> str:
    lines = [
        f"# Planted-damage check: {result.batch}",
        "",
        f"**{'Passed' if result.passed else 'Did not pass'}.** The panel must prefer the "
        f"undamaged story in at least {result.detection_threshold:.0%} of pairs, and each "
        "judge must give the same verdict in both orders in at least "
        f"{result.consistency_threshold:.0%}.",
        "",
        f"Panel ({', '.join(result.judges)}; every judge, both orders): {result.panel.show()} "
        "pairs.",
        "",
        "| Damage | Panel prefers the undamaged story |",
        "| --- | --- |",
        *(f"| {kind} | {tally.show()} |" for kind, tally in result.by_kind.items()),
        "",
        "| Judge | Prefers the undamaged story | Same verdict in both orders |",
        "| --- | --- | --- |",
        *(
            f"| {judge} | {result.by_judge[judge].show()} | "
            f"{result.position_consistency[judge].show()} |"
            for judge in result.judges
        ),
    ]
    return "\n".join(lines) + "\n"


def _owner_pick(first: int, second: int) -> Side | None:
    if first == second:
        return None
    return "A" if first > second else "B"


def agreement_result(batch: Path, chosen: Sequence[str] = ()) -> AgreementResult:
    """The panel's and each judge's verdicts against the owner's coherence scores."""
    read_key(batch)  # refuses while the batch is open
    view = read_view(batch)
    owner = read_judgements(batch)
    records = read_records(batch)
    judges = _judges(records, chosen)
    latest = _latest(records)
    panel = Tally()
    by_judge = {judge: Tally() for judge in judges}
    rows: list[AgreementRow] = []
    for number in range(1, len(view.pairs) + 1):
        judgement = owner.get(number)
        if judgement is None or judgement.a is None or judgement.b is None:
            continue
        a, b = judgement.a.scores.get(COHERENCE), judgement.b.scores.get(COHERENCE)
        if a is None or b is None:
            continue
        pick = _owner_pick(a, b)
        verdict = panel_preference(latest, judges, number)
        rows.append(AgreementRow(pair=number, owner=pick, panel=verdict))
        if pick is None:
            continue
        panel = panel.add(hit=verdict == pick)
        for judge in judges:
            by_judge[judge] = by_judge[judge].add(
                hit=judge_preference(latest, judge, number) == pick
            )
    return AgreementResult(
        batch=batch.name, judges=judges, pairs=rows, panel=panel, by_judge=by_judge
    )


def agreement_report(result: AgreementResult) -> str:
    lines = [
        f"# Agreement with the owner's coherence scores: {result.batch}",
        "",
        result.note,
        "",
        "Pairs the owner scored equal are left out. A tie from the panel counts as disagreement.",
        "",
        f"Panel: {result.panel.show()} pairs agree.",
        *(f"- {judge}: {result.by_judge[judge].show()}" for judge in result.judges),
    ]
    return "\n".join(lines) + "\n"


class CompareRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pair: int
    brief: str
    # The condition the panel prefers in both orders; None is a tie.
    winner: str | None


class CompareResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch: str
    judges: list[str]
    wins: dict[str, int]
    ties: int
    pairs: list[CompareRow]
    # Set when a registered protocol decides the comparison.
    protocol: str | None = None
    rule: str | None = None
    passed: bool | None = None


def decide(result: CompareResult, protocol_path: Path) -> CompareResult:
    """Apply a committed run protocol's rule, after checking it matches this comparison."""
    require_committed(protocol_path)
    protocol = load_protocol(protocol_path)
    root = repo_root(protocol_path)
    if result.batch != protocol.batch:
        raise BatchError(f"the protocol registers batch {protocol.batch!r}, not {result.batch!r}")
    if file_checksum(root / protocol.judge_config) != protocol.judge_config_sha256:
        raise BatchError(f"{protocol.judge_config} does not match the registered checksum")
    if sorted(result.judges) != sorted(protocol.judges):
        raise BatchError(f"the protocol counts {protocol.judges}, not {result.judges}")
    if sorted(result.wins) != sorted(protocol.conditions):
        raise BatchError(f"the protocol compares {protocol.conditions}, not {sorted(result.wins)}")
    passed = result.wins[protocol.winner] >= protocol.min_wins
    return result.model_copy(
        update={"protocol": protocol.id, "rule": protocol.rule, "passed": passed}
    )


def compare_result(batch: Path, chosen: Sequence[str] = ()) -> CompareResult:
    """Each condition's wins under the panel rule, and the ties, in a two-condition batch."""
    key = _unsealed_key(batch)
    records = read_records(batch)
    judges = _judges(records, chosen)
    if not judges:
        raise BatchError(f"batch {batch.name!r} has no pairwise judge verdicts yet")
    latest = _latest(records)
    wins = {source.condition: 0 for source in key.sources}
    rows: list[CompareRow] = []
    for number, pair in enumerate(key.pairs, 1):
        side = panel_preference(latest, judges, number)
        winner = None if side is None else (pair.a if side == "A" else pair.b).condition
        if winner is not None:
            wins[winner] += 1
        rows.append(CompareRow(pair=number, brief=pair.brief, winner=winner))
    ties = sum(row.winner is None for row in rows)
    return CompareResult(batch=batch.name, judges=judges, wins=wins, ties=ties, pairs=rows)


def compare_report(result: CompareResult) -> str:
    decision: list[str] = []
    if result.passed is not None:
        verdict = "Passed" if result.passed else "Did not pass"
        decision = [f"**{verdict}** under protocol `{result.protocol}`: {result.rule}", ""]
    lines = [
        f"# Judged comparison: {result.batch}",
        "",
        *decision,
        f"Judged by AI ({', '.join(result.judges)}). A version wins a pair only when every "
        "judge prefers it in both orders; anything else is a tie.",
        "",
        "| Version | Wins |",
        "| --- | --- |",
        *(f"| {condition} | {count} |" for condition, count in result.wins.items()),
        f"| tie | {result.ties} |",
        "",
        "| Pair | Brief | Winner |",
        "| --- | --- | --- |",
        *(
            f"| {row.pair} | {row.brief} | {row.winner or 'tie'} |"
            for row in sorted(result.pairs, key=lambda row: row.brief)
        ),
    ]
    return "\n".join(lines) + "\n"


def _write(batch: Path, result: BaseModel, report: str, stem: str) -> None:
    data = result.model_dump(mode="json")
    if isinstance(result, DamageResult):
        data["passed"] = result.passed
    write_text_lf(batch / f"{stem}-{RESULT}", json.dumps(data, indent=2) + "\n")
    write_text_lf(batch / f"{stem}-{REPORT}", report)


def configure(parser: argparse.ArgumentParser) -> None:
    sub = parser.add_subparsers(dest="review_command", required=True)
    build = sub.add_parser("damage-batch", help="pair undamaged and planted-damage stories")
    build.add_argument("run_dir", type=Path, help="the planted-damage run")
    build.add_argument("--name", required=True, help="the new batch's name")
    build.add_argument("--intact", default="continuity", help="the undamaged condition")
    build.add_argument("--damaged", nargs="+", required=True, help="the damaged conditions")
    build.add_argument("--seed", type=int, help="shuffle seed (default: random)")
    build.add_argument("--batches-dir", type=Path, default=DEFAULT_BATCHES_DIR)
    report = sub.add_parser("damage-report", help="score the judges on a planted-damage batch")
    report.add_argument("name", help="batch name")
    report.add_argument("--intact", default="continuity", help="the undamaged condition")
    report.add_argument("--batches-dir", type=Path, default=DEFAULT_BATCHES_DIR)
    report.add_argument("--judge", action="append", default=[], help=JUDGE_HELP)
    agree = sub.add_parser("agreement", help="compare the judges with the owner's scores")
    agree.add_argument("name", help="a closed batch the owner judged")
    agree.add_argument("--batches-dir", type=Path, default=DEFAULT_BATCHES_DIR)
    agree.add_argument("--judge", action="append", default=[], help=JUDGE_HELP)
    compare = sub.add_parser("compare", help="count each version's judged wins in a batch")
    compare.add_argument("name", help="a two-condition batch that no person reads")
    compare.add_argument("--batches-dir", type=Path, default=DEFAULT_BATCHES_DIR)
    compare.add_argument("--judge", action="append", default=[], help=JUDGE_HELP)
    compare.add_argument(
        "--protocol", type=Path, help="a committed run protocol whose rule decides the result"
    )


def run(args: argparse.Namespace) -> int:
    try:
        if args.review_command == "damage-batch":
            source = DamageRun(args.run_dir, args.intact, tuple(args.damaged))
            path = build_damage_batch(args.batches_dir, args.name, source, seed=args.seed)
            print(f"built batch {args.name!r}: {len(read_view(path).pairs)} pairs in {path}")
        elif args.review_command == "damage-report":
            batch = batch_dir(args.batches_dir, args.name)
            result = damage_result(batch, args.intact, args.judge)
            text = damage_report(result)
            _write(batch, result, text, "damage")
            print(text)
            return 0 if result.passed else 1
        elif args.review_command == "compare":
            batch = batch_dir(args.batches_dir, args.name)
            if args.protocol is not None:
                judges = load_protocol(args.protocol).judges
                compared = decide(compare_result(batch, judges), args.protocol)
            else:
                compared = compare_result(batch, args.judge)
            text = compare_report(compared)
            _write(batch, compared, text, "compare")
            print(text)
            if compared.passed is False:
                return 1
        else:
            batch = batch_dir(args.batches_dir, args.name)
            result = agreement_result(batch, args.judge)
            text = agreement_report(result)
            _write(batch, result, text, "agreement")
            print(text)
    except (OSError, ValueError, BatchError, ConfigError) as error:
        print(f"nde review: {error}", file=sys.stderr)
        return 2
    return 0
