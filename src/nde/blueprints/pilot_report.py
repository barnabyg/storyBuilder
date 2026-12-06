"""Summarise saved pilot evidence offline. Keep this report private until review."""

import argparse
import itertools
import json
from collections import Counter
from pathlib import Path
from typing import Any

from nde.blueprints.brief_local import URL, save
from nde.blueprints.brief_pilot import Design, run, usable


def read(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_bytes())


def usage(root: Path) -> dict[str, object]:
    counts: Counter[str] = Counter()
    seconds = cost = 0.0
    failures: list[str] = []
    requests = itertools.chain(root.rglob("generate.json"), root.rglob("*-v[123].json"))
    for path in requests:
        # Older writers staged unpublished JSON inside a TemporaryDirectory.
        if path.parent.name.startswith("tmp"):
            continue
        record = read(path)
        if record.get("url") != URL or "request" not in record:
            continue
        counts["calls"] += 1
        counts["ending_case_corrections"] += int("ending_case_from" in record)
        counts["retries"] += record["retries"]
        cost += record["cost_usd"]
        seconds += record.get("elapsed_s", 0)
        if record["status"] != "valid":
            failures.append(str(path.relative_to(root)))
        if tokens := record["usage"]:
            for key in ("prompt_tokens", "completion_tokens"):
                counts[key] += tokens[key]
        else:
            counts["unknown_usage"] += 1
    return {
        **counts,
        "elapsed_call_seconds": seconds,
        "cost_usd": cost,
        "invalid_or_pending": failures,
    }


def proposal(cell: Path, method: str) -> dict[str, str]:
    fit = read(cell / "fit" / method / "result.json")
    source = read(cell / "source" / method / "result.json")
    audit: dict[str, Any] = fit.get("knowledge") or {}
    traces: list[dict[str, str]] = audit.get("traces", [])
    verdict = str(fit.get("fit", "missing"))
    folder = cell / method
    generation = "usable" if usable(folder) else "missing"
    if any(folder.rglob("failure.json")):
        generation = "failed"
    knowledge = sorted({str(t["verdict"]) for t in traces})
    return {
        "method": method,
        "generation": generation,
        "fit": {"first": "cell core", "second": "alternative"}.get(verdict, verdict),
        "knowledge": ",".join(knowledge) or "missing",
        "source": (",".join(source["inspect"]) or "none flagged") if source else "missing",
    }


def comparison(cell: Path, left: str, right: str) -> dict[str, str]:
    pair = cell / "pairs" / f"{left}-{right}"
    private = pair / "creative/private"
    key = read(private / "key.json")
    creative = read(private / "result.json").get("outcome", "missing")
    if creative in key:
        creative = key[creative]["inputs"]["method"]
    votes: list[str] = []
    for order, a, b in (("forward", left, right), ("reverse", right, left)):
        vote = str(read(pair / order / "result.json").get("preferred", "missing"))
        votes.append({"A": a, "B": b}.get(vote, vote))
    coherence = votes[0] if votes[0] == votes[1] else "disagreement"
    return {
        "left": left,
        "right": right,
        "preference": creative,
        "coherence": "missing" if "missing" in votes else coherence,
    }


def margins(rows: list[dict[str, str]], fields: tuple[str, ...]) -> dict[str, object]:
    groups: dict[str, object] = {}
    for axis in ("seed", "core", "method"):
        for value in sorted({r[axis] for r in rows}):
            subset = [r for r in rows if r[axis] == value]
            groups[f"{axis}={value}"] = {f: dict(Counter(r[f] for r in subset)) for f in fields}
    return groups


def sides(pairs: list[dict[str, str]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for pair in pairs:
        for method, other in itertools.permutations((pair["left"], pair["right"])):
            relative = {method: "win", other: "loss"}
            strength, separator, winner = pair["preference"].rpartition(":")
            coherence = pair["coherence"]
            rows.append(
                {
                    **pair,
                    "method": method,
                    "preference": strength + separator + relative.get(winner, winner),
                    "coherence": relative.get(coherence, coherence),
                }
            )
    return rows


def report(root: Path) -> bool:
    design = Design.model_validate_json((root / "design.json").read_bytes())
    draws: list[dict[str, str]] = []
    pairs: list[dict[str, str]] = []
    for seed, core in design.cells():
        cell = root / seed / core
        labels = {"seed": seed, "core": core}
        draws.extend({**labels, **proposal(cell, m)} for m in design.methods)
        for a, b in itertools.combinations(design.methods, 2):
            row = {**labels, **comparison(cell, a, b)}
            pairs.append(row)
    complete = all(not {"missing", "failed"}.intersection(r.values()) for r in draws + pairs)
    save(
        root / "report.json",
        {
            "complete": complete,
            "usage": usage(root),
            "draws": draws,
            "pairs": pairs,
            "proposals": margins(draws, ("generation", "fit", "knowledge", "source")),
            "pair_sides": margins(sides(pairs), ("preference", "coherence")),
            "limitations": (
                "Each pair contributes two sides. Repeated seeds, cores and proposals are "
                "dependent. Same-model screens cannot establish human preference or generalisation."
            ),
        },
    )
    return complete


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--run", action="store_true", help="Run the local pilot before reporting")
    parser.add_argument("--repeat", action="store_true", help="Use the revised second pilot design")
    parser.add_argument("--fetch-source", action="store_true", help="Fetch missing original texts")
    args = parser.parse_args()
    if args.fetch_source and not args.run:
        parser.error("--fetch-source requires --run")
    if args.run:
        run(args.output, fetch=args.fetch_source, repeat=args.repeat)
    if not report(args.output):
        raise SystemExit("Incomplete pilot. Inspect report.json and individual attempts.")


if __name__ == "__main__":
    main()
