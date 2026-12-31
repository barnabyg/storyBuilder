"""`nde patterns`: the pattern pilot's commands (issue 115)."""

import argparse
import json
import os
import sys
from pathlib import Path

from nde.files import write_text_lf
from nde.llm.cache import DEFAULT_CACHE_PATH
from nde.llm.gateway import Gateway, Prompt
from nde.llm.ledger import DEFAULT_LEDGER_PATH, BudgetExceededError
from nde.llm.structured import StructuredOutputError
from nde.patterns import answer_key, define, discovery, rules
from nde.patterns.sources import (
    DEFAULT_MANIFEST,
    DEFAULT_RAW_DIR,
    SourceError,
    fetch,
    read_manifest,
    story_paragraphs,
)
from nde.patterns.structure import StructuralDefinition
from nde.runs.config import ConfigError, PromptRef
from nde.runs.prompts import load_template

KEY_REPORT = "answer-key.md"
KEY_RESULT = "answer-key.json"


def _call_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("config", type=Path, help="the definition config (YAML)")
    parser.add_argument("--cache", type=Path, default=Path(DEFAULT_CACHE_PATH))
    parser.add_argument("--ledger", type=Path, default=Path(DEFAULT_LEDGER_PATH))


def configure(parser: argparse.ArgumentParser) -> None:
    sub = parser.add_subparsers(dest="patterns_command", required=True)
    prepare = sub.add_parser(
        "prepare-discovery", help="fetch and screen reviewed discovery sources"
    )
    prepare.add_argument("--draft-version", type=int, choices=(2, 3), default=2)
    prepare.add_argument("--manifest", type=Path, default=discovery.MANIFEST)
    prepare.add_argument("--review", type=Path, default=discovery.REVIEW)
    prepare.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    prepare.add_argument("--report", type=Path, default=discovery.REPORT)
    get = sub.add_parser("fetch", help="download and check the manifest's source files")
    get.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    get.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    _call_options(sub.add_parser("define", help="write a structural definition per story"))
    key = sub.add_parser("answer-key", help="check definitions against the approved breakdowns")
    _call_options(key)
    key.add_argument("--out", type=Path, required=True, help="where to save the check")
    analyse = sub.add_parser("analyse", help="turn the definitions into a rulebook")
    _call_options(analyse)
    analyse.add_argument("--out", type=Path, required=True, help="where to save the rulebook")


def _options(args: argparse.Namespace) -> define.DefineOptions:
    return define.DefineOptions(dict(os.environ), args.cache, args.ledger)


def _define(args: argparse.Namespace) -> int:
    loaded = define.load(args.config)
    result = define.run(loaded, _options(args))
    print(f"written {len(result.written)}, already saved {len(result.skipped)}")
    for story, error in result.failed.items():
        print(f"failed {story}: {error}", file=sys.stderr)
    if result.stopped:
        print(f"stopped at the budget cap: {result.stopped}; run it again to continue")
    out = loaded.resolve(loaded.config.out_dir)
    print(f"new spend recorded in {out}: US${define.spent(out):.4f}")
    return 0 if not result.failed and not result.stopped else 1


def _key_checks(
    gateway: Gateway, analyst: define.Analyst, out: Path
) -> list[answer_key.StoryCheck]:
    checks: list[answer_key.StoryCheck] = []
    for story in answer_key.load_key():
        folder = out / story.id
        if (folder / define.DEFINITION).is_file():
            definition = define.read_definition(folder)
        else:
            definition, records = define.define_one(
                gateway, analyst, (story.title, story.author, story.paragraphs)
            )
            define.save(folder, None, definition, records)
        checks.append(answer_key.check(story, definition))
    return checks


def _answer_key(args: argparse.Namespace) -> int:
    loaded = define.load(args.config)
    config = loaded.config
    template = load_template(
        loaded.resolve(config.prompts_dir), config.prompt.template, config.prompt.version
    )
    analyst = define.Analyst(config.analyst, template, config.seed, config.max_repairs)
    gateway = define.gateway_for(loaded, _options(args))
    try:
        checks = _key_checks(gateway, analyst, args.out)
    finally:
        gateway.close()
    result = answer_key.decide(checks)

    text = answer_key.report(result)
    write_text_lf(
        args.out / KEY_RESULT, json.dumps(result.model_dump(mode="json"), indent=2) + "\n"
    )
    write_text_lf(args.out / KEY_REPORT, text)
    print(text)
    print(f"new spend: US${define.spent(args.out):.4f}")
    return 0 if result.passed else 1


OBSERVATIONS = PromptRef(template="pattern_observations", version=1)


def _analyse(args: argparse.Namespace) -> int:
    loaded = define.load(args.config)
    config = loaded.config
    manifest = read_manifest(loaded.resolve(config.manifest))
    raw_dir, out_dir = loaded.resolve(config.raw_dir), loaded.resolve(config.out_dir)
    definitions: dict[str, StructuralDefinition] = {}
    measures: list[rules.Measures] = []
    for source in manifest.stories:
        folder = out_dir / source.id
        if not (folder / define.DEFINITION).is_file():
            print(f"nde patterns: {source.id} has no definition yet", file=sys.stderr)
            return 2
        definition = define.read_definition(folder)
        definitions[source.id] = definition
        measures.append(rules.measure(source.id, definition, story_paragraphs(source, raw_dir)))
    rulebook = rules.build(measures)
    template = load_template(
        loaded.resolve(config.prompts_dir), OBSERVATIONS.template, OBSERVATIONS.version
    )
    prompt = Prompt(
        template.name,
        template.version,
        template.render(
            {"count": str(len(measures)), "definitions": rules.compact(definitions, measures)}
        ),
    )
    gateway = define.gateway_for(loaded, _options(args))
    try:
        found = gateway.structured(
            config.analyst,
            prompt,
            rules.Observations,
            seed=config.seed,
            max_repairs=config.max_repairs,
        )
    finally:
        gateway.close()
    rulebook = rules.with_observations(rulebook, found.value)
    rules.save(rulebook, args.out)
    cost = sum(completion.cost_usd for completion in found.attempts)
    print(rules.render(rulebook))
    print(f"saved to {args.out}; observation call cost US${cost:.4f}")
    return 0


def run(args: argparse.Namespace) -> int:
    try:
        if args.patterns_command == "prepare-discovery":
            return discovery.prepare(
                args.manifest, args.review, args.raw_dir, args.report, args.draft_version
            )
        if args.patterns_command == "fetch":
            fetched = fetch(read_manifest(args.manifest), args.raw_dir)
            print(f"fetched {len(fetched)} files; every source matches its checksum")
            return 0
        if args.patterns_command == "define":
            return _define(args)
        return _analyse(args) if args.patterns_command == "analyse" else _answer_key(args)
    except (ConfigError, SourceError, OSError) as error:
        print(f"nde patterns: {error}", file=sys.stderr)
        return 2
    except (BudgetExceededError, StructuredOutputError) as error:
        print(f"nde patterns: {error}", file=sys.stderr)
        return 1
