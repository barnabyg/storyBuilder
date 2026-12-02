"""`nde blueprints`: encoding stories into blueprints and the round trip (issue 118)."""

import argparse
import csv
import io
import json
import os
import sys
from dataclasses import replace
from difflib import SequenceMatcher
from pathlib import Path

from nde.blueprints import roundtrip, study, turns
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
from nde.llm.gateway import Gateway, Prompt
from nde.llm.ledger import DEFAULT_LEDGER_PATH, BudgetExceededError
from nde.llm.structured import StructuredOutputError
from nde.patterns import define
from nde.patterns.sources import SourceError, read_manifest, story_paragraphs
from nde.patterns.structure import StructuralDefinition, render_numbered
from nde.runs.config import ConfigError, PromptRef
from nde.runs.prompts import PromptTemplate, load_template
from nde.runs.state import Attribution, call_record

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
    trip.add_argument(
        "--scene-breaks",
        action="store_true",
        help="mark where each written scene starts before encoding",
    )
    trip.add_argument("--seed", type=int, help="encode with this seed instead of the config's")
    trip.add_argument("--cache", type=Path, default=Path(DEFAULT_CACHE_PATH))
    trip.add_argument("--ledger", type=Path, default=Path(DEFAULT_LEDGER_PATH))
    study.configure_define(
        sub.add_parser("draft-define", help="encode stories in the draft format")
    )
    study.configure_notes(sub.add_parser("draft-notes", help="a story's meaning notes"))
    study.configure_agree(
        sub.add_parser("agree", help="how far sets of encodings agree, field by field")
    )
    check = sub.add_parser("turns", help="ask the AI judge which big turns stories have")
    check.add_argument("config", type=Path, help="the turns config (a definition config)")
    check.add_argument("--blueprint", type=Path, required=True, help="the source blueprint")
    check.add_argument(
        "--set",
        nargs=3,
        action="append",
        required=True,
        metavar=("NAME", "RUN", "ROUNDTRIP"),
        help="a set of decoded stories: its name, its run and its round-trip folder",
    )
    check.add_argument("--condition", required=True, help="the runs' decoded condition")
    check.add_argument("--out", type=Path, required=True, help="where to save the check")
    check.add_argument("--cache", type=Path, default=Path(DEFAULT_CACHE_PATH))
    check.add_argument("--ledger", type=Path, default=Path(DEFAULT_LEDGER_PATH))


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


# Issue 118: decoded stories carry no scene breaks, and the encoder split them into up to
# five times as many scenes as were written. With `--scene-breaks`, a break line goes
# before each written scene after the first, found in the finished (repaired) story by
# its opening paragraph.
SCENE_BREAK = "* * *"
MARKED = "story-with-breaks.md"
# A scene's opening is found if its words match the story within this many words of its
# start; repairs sometimes reword the first few.
MAX_OPENING_SKIP = 20
_STRAIGHT = str.maketrans({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"'})


def written_scenes(story: Path) -> list[list[str]]:
    """The scenes of the story's last writing attempt, as paragraphs."""
    attempts = sorted(
        (p for p in (story / "attempts").glob("*") if p.name.isdigit()), key=lambda p: int(p.name)
    )
    if not attempts:
        raise ValueError(f"{story} has no writing attempts")
    scenes = sorted(attempts[-1].glob("scene-*.md"))
    return [story_text_paragraphs(p.read_text(encoding="utf-8")) for p in scenes]


def _words(paragraphs: list[str]) -> list[str]:
    return [
        word.lower().translate(_STRAIGHT) for paragraph in paragraphs for word in paragraph.split()
    ]


def scene_marked(paragraphs: list[str], scenes: list[list[str]]) -> list[str]:
    """`paragraphs` with a scene-break line before each written scene after the first.

    Repairs reword, join and split paragraphs, so the scenes are aligned with the story
    word by word. A break goes before the paragraph holding a scene's first word.
    """
    story = _words(paragraphs)
    paragraph_of = [n for n, p in enumerate(paragraphs) for _ in p.split()]
    written = [_words(scene) for scene in scenes]
    all_written = [word for scene in written for word in scene]
    blocks = SequenceMatcher(None, all_written, story, autojunk=False).get_matching_blocks()
    starts: list[int] = []
    offset = 0
    for number, scene in enumerate(written, start=1):
        if number > 1:
            block = next((b for b in blocks if b.size and b.a + b.size > offset), None)
            if block is None or block.a - offset > MAX_OPENING_SKIP:
                raise ValueError(f"scene {number}'s opening is not in the story")
            start = paragraph_of[block.b + max(0, offset - block.a)]
            if start <= (starts[-1] if starts else 0):
                raise ValueError(f"scene {number} starts inside the scene before it")
            starts.append(start)
        offset += len(scene)
    marked = list(paragraphs)
    for start in reversed(starts):
        marked.insert(start, SCENE_BREAK)
    return marked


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
    seed = config.seed if args.seed is None else args.seed
    analyst = define.Analyst(config.analyst, template, seed, config.max_repairs)
    encoder = encoder_name(loaded)
    stories = sorted((args.run / "stories" / args.condition).glob("*/r*/story.md"))
    if not stories:
        print(f"nde blueprints: no {args.condition} stories in {args.run}", file=sys.stderr)
        return 2
    texts: list[tuple[str, str, list[str]]] = []
    for path in stories:
        # The first repetition keeps the brief's bare name; later ones add theirs.
        rep = path.parent.name
        brief = path.parents[1].name + ("" if rep == "r1" else f"-{rep}")
        plan = json.loads((path.parent / "plan.json").read_text(encoding="utf-8"))
        paragraphs = story_text_paragraphs(path.read_text(encoding="utf-8"))
        if args.scene_breaks:
            try:
                paragraphs = scene_marked(paragraphs, written_scenes(path.parent))
            except ValueError as error:
                print(f"nde blueprints: {brief}: {error}", file=sys.stderr)
                return 2
            (args.out / brief).mkdir(parents=True, exist_ok=True)
            write_text_lf(args.out / brief / MARKED, "\n\n".join(paragraphs) + "\n")
        texts.append((brief, plan["title"], paragraphs))
    gateway = define.gateway_for(
        loaded, define.DefineOptions(dict(os.environ), args.cache, args.ledger)
    )
    comparisons: list[roundtrip.Comparison] = []
    decoded: list[roundtrip.Comparison] = []
    try:
        for brief, title, paragraphs in texts:
            definition = _encode_again(
                gateway, analyst, (title, "unknown", paragraphs), args.out / brief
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
                replace(analyst, seed=seed + 1),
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


TURNS = "turns.json"
TURNS_REPORT = "turns.md"
TURNS_PROMPT = PromptRef(template="blueprint_turns", version=1)


def _turns_of(
    gateway: Gateway,
    analyst: define.Analyst,
    story: tuple[str, list[str]],
    folder: Path,
) -> turns.Turns:
    if (folder / TURNS).is_file():
        return turns.Turns.model_validate_json((folder / TURNS).read_text(encoding="utf-8"))
    title, paragraphs = story
    template: PromptTemplate = analyst.template
    prompt = Prompt(
        template.name,
        template.version,
        template.render({"title": title, "story": render_numbered(paragraphs)}),
    )
    first = len(gateway.history)
    try:
        result = gateway.structured(
            analyst.binding,
            prompt,
            turns.bounded(len(paragraphs)),
            seed=analyst.seed,
            max_repairs=analyst.max_repairs,
        )
    finally:
        records = [
            call_record(gateway, Attribution(call=f"turns/{title}", repetition=0), n, c).model_dump(
                mode="json"
            )
            for n, c in enumerate(gateway.history[first:])
        ]
        folder.mkdir(parents=True, exist_ok=True)
        write_text_lf(folder / define.CALLS, "".join(json.dumps(r) + "\n" for r in records))
    value = turns.Turns.model_validate(result.value.model_dump())
    write_text_lf(folder / TURNS, value.model_dump_json(indent=2) + "\n")
    return value


def _encoded(path: Path) -> tuple[str, int | None] | None:
    if not path.is_file():
        return None
    blueprint = parse(path.read_text(encoding="utf-8"))
    return blueprint.ending, blueprint.point("MR")


def _turns(args: argparse.Namespace) -> int:
    loaded = define.load(args.config)
    config = loaded.config
    if config.prompt != TURNS_PROMPT:
        raise ConfigError(f"the turns config must use the {TURNS_PROMPT.template} prompt")
    template = load_template(
        loaded.resolve(config.prompts_dir), config.prompt.template, config.prompt.version
    )
    analyst = define.Analyst(config.analyst, template, config.seed, config.max_repairs)
    source = parse(args.blueprint.read_text(encoding="utf-8"))
    gateway = define.gateway_for(
        loaded, define.DefineOptions(dict(os.environ), args.cache, args.ledger)
    )
    readings: list[turns.Reading] = []
    original: turns.Reading | None = None
    try:
        for name, run_dir, trip in args.set:
            stories = sorted((Path(run_dir) / "stories" / args.condition).glob("*/r*/story.md"))
            for path in stories:
                rep = path.parent.name
                brief = path.parents[1].name + ("" if rep == "r1" else f"-{rep}")
                plan = json.loads((path.parent / "plan.json").read_text(encoding="utf-8"))
                paragraphs = story_text_paragraphs(path.read_text(encoding="utf-8"))
                found = _turns_of(
                    gateway, analyst, (plan["title"], paragraphs), args.out / name / brief
                )
                encoded = _encoded(Path(trip) / f"{args.condition}-{brief}.sbf")
                readings.append(turns.reading(f"{name} {brief}", found, paragraphs, encoded))
        manifest = read_manifest(loaded.resolve(config.manifest))
        story = next((s for s in manifest.stories if s.id == source.source), None)
        if story is not None:
            paragraphs = story_paragraphs(story, loaded.resolve(config.raw_dir))
            found = _turns_of(gateway, analyst, (story.title, paragraphs), args.out / story.id)
            original = turns.reading(
                f"{story.id} (source)", found, paragraphs, (source.ending, source.point("MR"))
            )
    finally:
        gateway.close()
    text = turns.report(readings, original)
    write_text_lf(args.out / TURNS_REPORT, text)
    print(text, end="")
    print(f"new spend recorded in {args.out}: US${_spent(args.out):.4f}")
    return 0


def _spent(out_dir: Path) -> float:
    total = 0.0
    for path in out_dir.rglob(define.CALLS):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line:
                total += float(json.loads(line)["cost_usd"])
    return total


def run(args: argparse.Namespace) -> int:
    commands = {
        "encode": _encode,
        "turns": _turns,
        "draft-define": study.define_drafts,
        "agree": study.agree,
        "draft-notes": study.meaning_notes,
        "roundtrip": _roundtrip,
    }
    try:
        return commands[args.blueprints_command](args)
    except (ConfigError, SourceError, OSError, BlueprintError) as error:
        print(f"nde blueprints: {error}", file=sys.stderr)
        return 2
    except (BudgetExceededError, StructuredOutputError) as error:
        print(f"nde blueprints: {error}", file=sys.stderr)
        return 1
