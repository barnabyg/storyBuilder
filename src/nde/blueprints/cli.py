"""`nde blueprints`: encoding stories into blueprints and the round trip (issue 118)."""

import argparse
import csv
import io
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

from nde.blueprints import roundtrip
from nde.blueprints.blueprint import (
    ROW_FIELDS,
    Blueprint,
    BlueprintError,
    from_definition,
    parse,
    render,
    rows,
)
from nde.files import write_text_lf
from nde.llm.cache import DEFAULT_CACHE_PATH
from nde.llm.gateway import Gateway
from nde.llm.ledger import DEFAULT_LEDGER_PATH, BudgetExceededError
from nde.llm.structured import StructuredOutputError
from nde.patterns import define
from nde.patterns.sources import SourceError, read_manifest, story_paragraphs
from nde.patterns.structure import StructuralDefinition
from nde.runs.config import ConfigError
from nde.runs.prompts import load_template

REPORT = "roundtrip.md"
RESULT = "roundtrip.json"
# The source story encoded a second time with another seed: how far two encodings of the
# same story differ, for reading the round trip against.
AGAIN = "source-again"


def configure(parser: argparse.ArgumentParser) -> None:
    sub = parser.add_subparsers(dest="blueprints_command", required=True)
    encode = sub.add_parser("encode", help="turn a saved structural definition into a blueprint")
    encode.add_argument("config", type=Path, help="the definition config (YAML)")
    encode.add_argument("story", help="the story's id in the config's manifest")
    encode.add_argument("--out", type=Path, required=True, help="where to save the blueprint")
    trip = sub.add_parser("roundtrip", help="encode decoded stories and compare blueprints")
    trip.add_argument("config", type=Path, help="the definition config (YAML)")
    trip.add_argument("--blueprint", type=Path, required=True, help="the source blueprint")
    trip.add_argument("--run", type=Path, required=True, help="the run with decoded stories")
    trip.add_argument("--condition", required=True, help="the run's decoded condition")
    trip.add_argument("--out", type=Path, required=True, help="where to save the round trip")
    trip.add_argument("--cache", type=Path, default=Path(DEFAULT_CACHE_PATH))
    trip.add_argument("--ledger", type=Path, default=Path(DEFAULT_LEDGER_PATH))


def encoder_name(loaded: define.LoadedDefine) -> str:
    config = loaded.config
    return (
        f"{config.analyst.provider}/{config.analyst.model} "
        f"{config.prompt.template}@{config.prompt.version}"
    )


def save_blueprint(blueprint: Blueprint, folder: Path, name: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.sbf"
    write_text_lf(path, render(blueprint))
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=ROW_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows(blueprint))
    write_text_lf(folder / f"{name}.csv", buffer.getvalue())
    return path


def _encode(args: argparse.Namespace) -> int:
    loaded = define.load(args.config)
    config = loaded.config
    manifest = read_manifest(loaded.resolve(config.manifest))
    source = next((s for s in manifest.stories if s.id == args.story), None)
    if source is None:
        print(f"nde blueprints: no story {args.story} in the manifest", file=sys.stderr)
        return 2
    definition = define.read_definition(loaded.resolve(config.out_dir) / source.id)
    paragraphs = story_paragraphs(source, loaded.resolve(config.raw_dir))
    blueprint = from_definition(
        definition, paragraphs, source=source.id, encoder=encoder_name(loaded)
    )
    path = save_blueprint(blueprint, args.out, source.id)
    print(render(blueprint), end="")
    print(f"saved to {path} and {path.with_suffix('.csv')}; no model calls")
    return 0


def story_text_paragraphs(text: str) -> list[str]:
    return [p.strip() for p in text.split("\n\n") if p.strip() and not p.startswith("#")]


def _encode_again(
    gateway: Gateway,
    analyst: define.Analyst,
    story: tuple[str, str, list[str]],
    folder: Path,
) -> StructuralDefinition:
    if (folder / define.DEFINITION).is_file():
        return define.read_definition(folder)
    definition, records = define.define_one(gateway, analyst, story)
    define.save(folder, None, definition, records)
    return definition


def _roundtrip(args: argparse.Namespace) -> int:
    loaded = define.load(args.config)
    config = loaded.config
    source = parse(args.blueprint.read_text(encoding="utf-8"))
    template = load_template(
        loaded.resolve(config.prompts_dir), config.prompt.template, config.prompt.version
    )
    analyst = define.Analyst(config.analyst, template, config.seed, config.max_repairs)
    encoder = encoder_name(loaded)
    stories = sorted((args.run / "stories" / args.condition).glob("*/r*/story.md"))
    if not stories:
        print(f"nde blueprints: no {args.condition} stories in {args.run}", file=sys.stderr)
        return 2
    gateway = define.gateway_for(
        loaded, define.DefineOptions(dict(os.environ), args.cache, args.ledger)
    )
    comparisons: list[roundtrip.Comparison] = []
    decoded: list[roundtrip.Comparison] = []
    try:
        for path in stories:
            # The first repetition keeps the brief's bare name; later ones add theirs.
            rep = path.parent.name
            brief = path.parents[1].name + ("" if rep == "r1" else f"-{rep}")
            plan = json.loads((path.parent / "plan.json").read_text(encoding="utf-8"))
            paragraphs = story_text_paragraphs(path.read_text(encoding="utf-8"))
            definition = _encode_again(
                gateway, analyst, (plan["title"], "unknown", paragraphs), args.out / brief
            )
            name = f"{args.condition}-{brief}"
            new = from_definition(definition, paragraphs, source=name, encoder=encoder)
            save_blueprint(new, args.out, name)
            comparisons.append(roundtrip.compare(source, new, brief))
        decoded = list(comparisons)
        manifest = read_manifest(loaded.resolve(config.manifest))
        original = next((s for s in manifest.stories if s.id == source.source), None)
        if original is not None:
            paragraphs = story_paragraphs(original, loaded.resolve(config.raw_dir))
            definition = _encode_again(
                gateway,
                replace(analyst, seed=config.seed + 1),
                (original.title, original.author, paragraphs),
                args.out / AGAIN,
            )
            again = from_definition(definition, paragraphs, source=AGAIN, encoder=encoder)
            save_blueprint(again, args.out, AGAIN)
            comparisons.append(
                roundtrip.compare(source, again, f"{original.id}, encoded again (reference)")
            )
    finally:
        gateway.close()
    text = roundtrip.report(source, comparisons)
    write_text_lf(args.out / REPORT, text)
    write_text_lf(
        args.out / RESULT,
        json.dumps([c.model_dump(mode="json") for c in comparisons], indent=2) + "\n",
    )
    print(text, end="")
    print(f"new spend recorded in {args.out}: US${define.spent(args.out):.4f}")
    return 0 if all(c.passed for c in decoded) else 1


def run(args: argparse.Namespace) -> int:
    try:
        if args.blueprints_command == "encode":
            return _encode(args)
        return _roundtrip(args)
    except (ConfigError, SourceError, OSError, BlueprintError) as error:
        print(f"nde blueprints: {error}", file=sys.stderr)
        return 2
    except (BudgetExceededError, StructuredOutputError) as error:
        print(f"nde blueprints: {error}", file=sys.stderr)
        return 1
