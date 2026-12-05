"""Prepare a blind pilot reading and retain the owner's exact responses offline."""

import argparse
import itertools
import json
import secrets
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from nde.blueprints.brief_local import DEVELOPMENT, save
from nde.blueprints.brief_pilot import usable
from nde.blueprints.creative_review import Candidate, packet, read_draw
from nde.files import append_line, checksum_lf, write_text_lf

type Pair = dict[str, str]
SAMPLE = 6


def _score(rows: tuple[Pair, ...]) -> tuple[int, int, int, int]:
    """Prefer both guided wins and non-wins, then balance contrasts and material."""
    controls = [r["preference"] for r in rows if r["left"] == "seed"]
    coverage = int(any(v in ("direct", "backwards") for v in controls)) + int(
        any(v in ("seed", "tie", "disagreement") for v in controls)
    )
    contrasts = Counter((r["left"], r["right"]) for r in rows)
    material = [Counter(r[field] for r in rows) for field in ("seed", "core")]
    return (
        coverage,
        -sum(n * n for n in contrasts.values()),
        -sum(n * n for counts in material for n in counts.values()),
        len({(r["seed"], r["core"]) for r in rows}),
    )


def prepare(root: Path) -> None:
    rows: list[Pair] = json.loads((root / "report.json").read_bytes())["pairs"]
    folders = {
        root / row["seed"] / row["core"] / row[side] for row in rows for side in ("left", "right")
    }
    candidates: dict[Path, Candidate] = {}
    for folder in folders:
        if (draw := usable(folder)) is not None:
            candidates[folder] = read_draw(draw)
    readable = [
        row
        for row in rows
        if all(root / row["seed"] / row["core"] / row[s] in candidates for s in ("left", "right"))
    ]
    if not readable:
        raise ValueError("No readable pairs")
    design = root / "design.json"
    version = json.loads(design.read_bytes())["version"] if design.exists() else 1
    size = len(readable) if version == DEVELOPMENT else min(SAMPLE, len(readable))
    groups = itertools.combinations(readable, size)
    chosen = max(groups, key=_score)
    owner = root / "owner"
    owner.mkdir()
    (owner / "private").mkdir()
    swap: dict[tuple[str, str], bool] = {}
    key: list[Pair] = []
    for number, row in enumerate(
        sorted(chosen, key=lambda r: checksum_lf(json.dumps(r).encode())), 1
    ):
        contrast = row["left"], row["right"]
        if contrast not in swap:
            swap[contrast] = bool(secrets.randbelow(2))
        a, b = contrast[::-1] if swap[contrast] else contrast
        swap[contrast] = not swap[contrast]
        cell = root / row["seed"] / row["core"]
        text = packet(candidates[cell / a], candidates[cell / b], version=version)
        write_text_lf(owner / f"{number}.txt", text)
        key.append({**row, "A": a, "B": b, "sha256": checksum_lf(text.encode())})
    save(owner / "private/key.json", key)


CHOICES = ("A", "B", "tie", "unknown")
DECISIONS = ("scale", "revise", "stop")


def _key(root: Path) -> list[Pair]:
    owner = root / "owner"
    rows: list[Pair] = json.loads((owner / "private/key.json").read_bytes())
    for number, row in enumerate(rows, 1):
        if checksum_lf((owner / f"{number}.txt").read_bytes()) != row["sha256"]:
            raise ValueError(f"Reading copy {number} changed")
    return rows


def _history(root: Path) -> list[dict[str, Any]]:
    path = root / "owner/private/history.jsonl"
    return [json.loads(line) for line in path.read_bytes().splitlines()] if path.exists() else []


def _record(root: Path, **event: object) -> None:
    record = {"at": datetime.now(UTC).isoformat(), **event}
    append_line(root / "owner/private/history.jsonl", json.dumps(record, ensure_ascii=False))


def answer(root: Path, number: int, choice: str, words: str, *, strength: str = "unknown") -> None:
    if not 1 <= number <= len(_key(root)) or choice not in CHOICES:
        raise ValueError("Expected packet number and preference")
    if strength != "unknown" and (strength not in ("slight", "clear") or choice not in ("A", "B")):
        raise ValueError("Only an explicit preference can have slight or clear strength")
    if choice == "tie":
        strength = "none"
    blind = not any(e["kind"] == "disclosure" for e in _history(root))
    _record(
        root,
        kind="answer",
        number=number,
        choice=choice,
        words=words,
        blind=blind,
        strength=strength,
    )


def compare(root: Path) -> list[Pair]:
    history = _history(root)
    result: list[Pair] = []
    for number, row in enumerate(_key(root), 1):
        votes = [e for e in history if e.get("number") == number]
        if not votes:
            raise ValueError(f"Owner preference pending for packet {number}")
        blind_vote = [e for e in votes if e["blind"]][-1]
        blind = str(blind_vote["choice"])
        original = row.get(blind, blind)
        latest = str(votes[-1]["choice"])
        ai = row["preference"]
        agreement = "agree" if original == ai else "differ"
        if original == "unknown":
            agreement = "unknown"
        elif ai in ("missing", "disagreement"):
            agreement = "unsettled"
        result.append(
            {
                **row,
                "blind_owner": original,
                "blind_strength": blind_vote.get("strength", "unknown"),
                "owner_strength": votes[-1].get("strength", "unknown"),
                "owner": row.get(latest, latest),
                "agreement": agreement,
            }
        )
    if not any(e["kind"] == "disclosure" for e in history):
        _record(root, kind="disclosure")
    save(root / "owner/private/comparison.json", result)
    return result


def decide(root: Path, decision: str, words: str) -> None:
    if not any(e["kind"] == "disclosure" for e in _history(root)):
        raise ValueError("Decision requires disclosure and owner review")
    if decision not in DECISIONS or not words.strip():
        raise ValueError("Expected explicit decision and owner's words")
    compare(root)
    _record(root, kind="decision", decision=decision, words=words)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("prepare")
    vote = commands.add_parser("answer")
    vote.add_argument("number", type=int)
    vote.add_argument("choice", choices=CHOICES)
    vote.add_argument("words", nargs="?", default="")
    vote.add_argument("--strength", choices=("slight", "clear", "unknown"), default="unknown")
    commands.add_parser("compare")
    decision = commands.add_parser("decide")
    decision.add_argument("decision", choices=DECISIONS)
    decision.add_argument("words")
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.root)
    elif args.command == "answer":
        answer(args.root, args.number, args.choice, args.words, strength=args.strength)
    elif args.command == "compare":
        compare(args.root)
    else:
        decide(args.root, args.decision, args.words)


if __name__ == "__main__":
    main()
