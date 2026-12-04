"""Run the frozen exploratory brief comparison on loopback only."""

import itertools
import json
from collections.abc import Callable, Iterator
from functools import partial
from pathlib import Path

from nde.blueprints import creative_review, source_review, structure_review
from nde.blueprints.brief_core import load_core
from nde.blueprints.brief_local import Local, save
from nde.blueprints.brief_screen import compare_order
from nde.blueprints.construct import Draft, Seed, generate
from nde.blueprints.screen_pair import anonymous
from nde.files import checksum_lf
from nde.llm.config import Strict
from nde.patterns.sources import (
    DEFAULT_MANIFEST,
    DEFAULT_RAW_DIR,
    PatternManifest,
    read_manifest,
    story_paragraphs,
)
from nde.patterns.sources import fetch as fetch_sources

DESIGN = Path("examples/brief-pilot")
CORES = Path("data/blueprints/core")


class Design(Strict):
    version: int
    base: str
    seeds: list[str]
    cores: list[str]
    methods: list[str]
    first_draw: int
    allocation: str
    analysis: str
    review: str

    def cells(self) -> Iterator[tuple[str, str]]:
        return itertools.product(self.seeds, self.cores)


def freeze(root: Path, path: Path) -> Path:
    target = root / path.name
    if not target.exists():
        target.write_bytes(path.read_bytes())
    if checksum_lf(target.read_bytes()) != checksum_lf(path.read_bytes()):
        raise ValueError(f"Frozen input changed: {path}")
    return target


def attempt(folder: Path, action: Callable[[], object]) -> None:
    """An existing attempt, including an interrupted one, is never replaced."""
    if folder.exists():
        return
    try:
        action()
    except Exception as error:
        folder.mkdir(parents=True, exist_ok=True)
        save(folder / "failure.json", {"error": str(error)})


def usable(folder: Path) -> Path | None:
    draws = list(folder.glob("brief-*"))
    if len(draws) != 1:
        return None
    draw = draws[0]
    if (draw / "private/failure.json").exists() or not (
        draw / "dev" / f"{draw.name}.yaml"
    ).exists():
        return None
    return draw


def construct_cell(cell: Path, seed: Seed, core: Path, methods: list[str], start: int) -> None:
    for number, method in enumerate(methods, start):
        folder = cell / method
        if folder.exists():
            for path in folder.glob("brief-*/private/input.json"):
                expected: dict[str, object] = {
                    "version": 1,
                    "seed": seed.model_dump(),
                    "draw": number,
                    "method": method,
                }
                if method != "seed":
                    expected["core"] = load_core(core)
                if json.loads(path.read_bytes()) != expected:
                    raise ValueError(f"Existing draw differs from the frozen allocation: {path}")
            continue
        try:
            generate(
                folder,
                seed,
                number,
                None if method == "seed" else core,
                backwards=method == "backwards",
            )
        except Exception as error:
            folder.mkdir(parents=True, exist_ok=True)
            save(folder / "failure.json", {"error": str(error)})


def resemblance(draw: Path, original: str, out: Path) -> None:
    out.mkdir(parents=True)
    result = source_review.assess(
        Local(out, 2400, judge=True), 1, original, Draft.model_validate_json(anonymous(draw))
    )
    save(out / "result.json", {"inspect": result.concerns(), "assessment": result.model_dump()})


def coherence(first: Path, second: Path, out: Path) -> None:
    out.mkdir(parents=True)
    vote = compare_order(
        anonymous(first), anonymous(second), "coherence-v1", Local(out, 2400, judge=True).ask
    )
    save(out / "result.json", vote.model_dump())


def evaluate(cell: Path, methods: list[str], core: Path, alternative: Path, original: str) -> None:
    draws = {m: usable(cell / m) for m in methods}
    for method, draw in draws.items():
        if draw is None:
            continue
        fit = cell / "fit" / method
        source = cell / "source" / method
        attempt(fit, partial(structure_review.review, draw, core, alternative, fit))
        attempt(source, partial(resemblance, draw, original, source))
    for left, right in itertools.combinations(methods, 2):
        a, b = draws[left], draws[right]
        if a is None or b is None:
            continue
        pair = cell / "pairs" / f"{left}-{right}"
        creative = pair / "creative"
        attempt(creative, partial(creative_review.compare, a, b, creative))
        for order, first, second in (("forward", a, b), ("reverse", b, a)):
            out = pair / order
            attempt(out, partial(coherence, first, second, out))


def run(root: Path, *, fetch: bool = False) -> None:
    root.mkdir(parents=True, exist_ok=True)
    design = Design.model_validate_json(freeze(root, DESIGN / "design.json").read_bytes())
    seeds = {
        s: Seed.model_validate_json(freeze(root, DESIGN / f"{s}.json").read_bytes())
        for s in design.seeds
    }
    cores = {c: freeze(root, CORES / f"{c}.sbf") for c in design.cores}
    sources = {s.id: s for s in read_manifest(DEFAULT_MANIFEST).stories}
    if fetch:
        fetch_sources(PatternManifest(stories=[sources[c] for c in cores]), DEFAULT_RAW_DIR)
    originals = {c: "\n\n".join(story_paragraphs(sources[c], DEFAULT_RAW_DIR)) for c in cores}
    for index, (seed, core) in enumerate(design.cells()):
        construct_cell(
            root / seed / core,
            seeds[seed],
            cores[core],
            design.methods,
            design.first_draw + index * len(design.methods),
        )
    for seed, core in design.cells():
        (alternative,) = (path for name, path in cores.items() if name != core)
        evaluate(root / seed / core, design.methods, cores[core], alternative, originals[core])
