"""Report the frozen development comparison offline, or run it on local KoboldCpp."""

import argparse
import itertools
from collections import Counter
from pathlib import Path, PureWindowsPath
from statistics import fmean
from typing import Any, cast

from nde.blueprints import pilot_report
from nde.blueprints.brief_local import save
from nde.blueprints.brief_pilot import Design, run
from nde.blueprints.pilot_report import read
from nde.blueprints.structure_review import ORDERS

type Row = dict[str, str]


def _preference(root: Path, row: Row) -> str:
    winner = row["preference"]
    if winner in {"missing", "tie", "disagreement"}:
        return winner
    cell = root / row["seed"] / row["core"]
    private = cell / "pairs" / f"{row['left']}-{row['right']}" / "creative/private"
    orders = read(private / "result.json")["orders"]
    strengths = {orders[order]["strength"] for order in ("forward", "reverse")}
    if not strengths <= {"clear", "slight"}:
        raise ValueError(f"Invalid strength for a directional preference in {private}")
    strength = "mixed" if len(strengths) > 1 else next(iter(strengths))
    return f"{strength}:{winner}"


def _summary(rows: list[Row]) -> dict[str, object]:
    by_seed: dict[str, object] = {}
    scores: list[float] = []
    for seed in sorted({r["seed"] for r in rows}):
        subset = [r for r in rows if r["seed"] == seed]
        counts = Counter(r["preference"] for r in subset)
        valid = len(subset) - counts["missing"]
        net = None
        if valid:
            left, right = subset[0]["left"], subset[0]["right"]
            net = (counts[f"clear:{left}"] - counts[f"clear:{right}"]) / valid
            scores.append(net)
        by_seed[seed] = {
            "preference": dict(counts),
            "net_clear": net,
            "coherence": dict(Counter(r["coherence"] for r in subset)),
        }
    return {
        "planned": len(rows),
        "by_seed": by_seed,
        "seeds_with_votes": len(scores),
        "equal_seed_net_clear": fmean(scores) if scores else None,
        "preference": dict(Counter(r["preference"] for r in rows)),
        "coherence": dict(Counter(r["coherence"] for r in rows)),
    }


def _contrasts(design: Design, pairs: list[Row]) -> dict[str, object]:
    contrasts: dict[str, object] = {}
    for left, right in itertools.combinations(design.methods, 2):
        rows = [r for r in pairs if (r["left"], r["right"]) == (left, right)]
        contrasts[f"{left}-{right}"] = {
            "all": _summary(rows),
            "by_core": {c: _summary([r for r in rows if r["core"] == c]) for c in design.cores},
            "without_core": {
                c: _summary([r for r in rows if r["core"] != c]) for c in design.cores
            },
        }
    return contrasts


def _usage(root: Path, design: Design) -> dict[str, dict[str, float]]:
    totals: dict[str, dict[str, float]] = {}
    for seed, core in design.cells():
        cell = root / seed / core
        jobs: list[tuple[Path, tuple[str, ...]]] = [
            (path, (method,))
            for method in design.methods
            for path in (cell / method, cell / "fit" / method, cell / "source" / method)
        ]
        jobs.extend(
            (cell / "pairs" / f"{a}-{b}", (a, b))
            for a, b in itertools.combinations(design.methods, 2)
        )
        for path, methods in jobs:
            usage = pilot_report.usage(path)
            weights = {f"seed={seed}": 1.0, f"core={core}": 1.0}
            weights.update({f"method={m}": 1 / len(methods) for m in methods})
            for group, weight in weights.items():
                target = totals.setdefault(group, {"calls": 0.0, "unknown_usage": 0.0})
                for name, value in usage.items():
                    amount = len(cast(list[object], value)) if isinstance(value, list) else value
                    if isinstance(amount, int | float):
                        target[name] = target.get(name, 0.0) + weight * amount
    return totals


def _copying(assessment: dict[str, Any]) -> str:
    if not assessment:
        return "missing"
    dimensions = [v for k, v in assessment.items() if k != "shared_structure"]
    levels = ["none", "possible", "strong"]
    severity = max((d["severity"] for d in dimensions), key=levels.index)
    return severity + (", uncertain" if any(d["uncertain"] for d in dimensions) else "")


def _draw(root: Path, row: Row) -> Row:
    cell = root / row["seed"] / row["core"]
    fit = cell / "fit" / row["method"]
    paths = read(fit / "design.json").get("paths")
    orders = read(fit / "result.json").get("orders", {})
    scores: dict[str, list[str]] = {"first": [], "second": []}
    for step, _, _ in ORDERS:
        order = orders.get(step)
        for target, values in scores.items():
            if not order:
                values.append("missing")
                continue
            label = next(k for k, v in order["labels"].items() if v == target)
            values.append(order["assessment"][label]["fit"])
    source = read(cell / "source" / row["method"] / "result.json")
    return {
        **row,
        "alternative": PureWindowsPath(paths[1]).stem.removesuffix("-core") if paths else "missing",
        "cell_fit": "/".join(scores["first"]),
        "alternative_fit": "/".join(scores["second"]),
        "copying": _copying(source.get("assessment", {})),
    }


def _sides(pairs: list[Row]) -> list[Row]:
    sides: list[Row] = []
    for pair in pairs:
        for method, other in itertools.permutations((pair["left"], pair["right"])):
            relative = {method: "win", other: "loss"}
            strength, separator, winner = pair["preference"].rpartition(":")
            coherence = pair["coherence"]
            sides.append(
                {
                    **pair,
                    "method": method,
                    "preference": strength + separator + relative.get(winner, winner),
                    "coherence": relative.get(coherence, coherence),
                }
            )
    return sides


def report(root: Path) -> bool:
    """Rebuild both the ordinary pilot summary and the strength-aware development report."""
    complete = pilot_report.report(root)
    design = Design.model_validate_json((root / "design.json").read_bytes())
    pilot = read(root / "report.json")
    pairs: list[Row] = [{**row, "preference": _preference(root, row)} for row in pilot["pairs"]]
    draws = [_draw(root, row) for row in pilot["draws"]]
    fields = ("generation", "fit", "cell_fit", "alternative_fit", "knowledge", "source", "copying")
    save(
        root / "development.json",
        {
            "draws": draws,
            "proposals": pilot_report.margins(draws, fields),
            "pair_sides": pilot_report.margins(_sides(pairs), ("preference", "coherence")),
            "complete": complete,
            "usage": _usage(root, design),
            "pairs": pairs,
            "contrasts": _contrasts(design, pairs),
        },
    )
    return complete


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--run", action="store_true", help="Start or resume the local study")
    parser.add_argument("--fetch-source", action="store_true", help="Fetch missing source texts")
    args = parser.parse_args()
    if args.fetch_source and not args.run:
        parser.error("--fetch-source requires --run")
    if args.run:
        run(args.output, fetch=args.fetch_source, development=True)
    if not report(args.output):
        raise SystemExit("Incomplete coverage. Inspect development.json and individual attempts.")


if __name__ == "__main__":
    main()
