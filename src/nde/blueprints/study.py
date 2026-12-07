"""`nde blueprints draft-define` and `nde blueprints agree`: the format study (issue 118).

`draft-define` encodes a manifest's stories in the draft format (nde.blueprints.draft),
saved and resumed like `nde patterns define`. `agree` reads two or more sets of saved
encodings of the same stories, SBF1 or draft, and reports how far each named pair of
sets agrees, field by field, averaged over the stories both have.
"""

import argparse
import json
import os
from pathlib import Path
from statistics import mean

from nde.blueprints import bulk, draft
from nde.blueprints.blueprint import parse
from nde.files import write_text_lf
from nde.llm.cache import DEFAULT_CACHE_PATH
from nde.llm.ledger import DEFAULT_LEDGER_PATH
from nde.patterns import define
from nde.patterns.sources import read_manifest, story_paragraphs
from nde.patterns.structure import StructuralDefinition
from nde.runs.config import ConfigError

DRAFT_TEMPLATE = "blueprint_draft"


def configure_define(encode: argparse.ArgumentParser) -> None:
    encode.add_argument("config", type=Path, help="a definition config with the draft prompt")
    encode.add_argument(
        "--batch-seconds", type=int, help="enable resumable local batches with this hard wall limit"
    )
    encode.add_argument("--out", type=Path, help="override the batch output directory")
    encode.add_argument("--max-new", type=int, help="attempt only this many pending stories")
    encode.add_argument("--cache", type=Path, default=Path(DEFAULT_CACHE_PATH))
    encode.add_argument("--ledger", type=Path, default=Path(DEFAULT_LEDGER_PATH))


def configure_notes(notes: argparse.ArgumentParser) -> None:
    notes.add_argument("config", type=Path, help="the draft definition config")
    notes.add_argument("story", help="the story's id in the config's manifest")
    notes.add_argument("--blueprint", type=Path, required=True, help="the decoder's blueprint")
    notes.add_argument("--out", type=Path, required=True, help="the notes file to write")


def configure_agree(agree: argparse.ArgumentParser) -> None:
    agree.add_argument(
        "--set",
        nargs=2,
        action="append",
        required=True,
        metavar=("NAME", "CONFIG"),
        help="a set of saved encodings: a name and its definition config; repeat",
    )
    agree.add_argument(
        "--pair", nargs=2, action="append", required=True, metavar=("A", "B"), help="repeat"
    )
    agree.add_argument("--out", type=Path, required=True, help="the report to write (Markdown)")


def define_drafts(args: argparse.Namespace) -> int:
    loaded = define.load(args.config)
    options = define.DefineOptions(dict(os.environ), args.cache, args.ledger)
    version = loaded.config.prompt.version
    if args.batch_seconds is not None:
        with bulk.deadline(args.batch_seconds):
            root = args.out or loaded.resolve(loaded.config.out_dir)
            return bulk.run(loaded, options, root, args.max_new)
    if args.out is not None or args.max_new is not None:
        raise ConfigError("--out and --max-new require --batch-seconds")
    if (loaded.resolve(loaded.config.out_dir) / "batch.json").exists():
        raise ConfigError("resume this batch with --batch-seconds")
    result = define.run(loaded, options, lambda n: draft.bounded(n, version))
    print(f"written {len(result.written)}, already saved {len(result.skipped)}")
    for story, error in result.failed.items():
        print(f"failed {story}: {error}")
    if result.stopped:
        print(f"stopped at the budget cap: {result.stopped}; run it again to continue")
    print(f"new spend recorded: US${define.spent(loaded.resolve(loaded.config.out_dir)):.4f}")
    return 1 if result.failed or result.stopped else 0


def meaning_notes(args: argparse.Namespace) -> int:
    """Write a story's meaning notes, from its draft encoding, for the decoder."""
    loaded = define.load(args.config)
    manifest = read_manifest(loaded.resolve(loaded.config.manifest))
    source = next((s for s in manifest.stories if s.id == args.story), None)
    if source is None:
        print(f"nde blueprints: no story {args.story} in the manifest")
        return 2
    data = json.loads(
        (loaded.resolve(loaded.config.out_dir) / source.id / define.DEFINITION).read_text(
            encoding="utf-8"
        )
    )
    data.pop("source", None)
    definition = draft.schema(loaded.config.prompt.version).model_validate(data)
    blueprint = parse(args.blueprint.read_text(encoding="utf-8"))
    paragraphs = story_paragraphs(source, loaded.resolve(loaded.config.raw_dir))
    text = "\n".join(draft.meaning_lines(definition, paragraphs, blueprint.scene_at)) + "\n"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_text_lf(args.out, text)
    print(text, end="")
    return 0


def readings(config: Path) -> dict[str, draft.Reading]:
    """Every saved encoding of a config's stories, as readings."""
    loaded = define.load(config)
    manifest = read_manifest(loaded.resolve(loaded.config.manifest))
    out_dir, raw_dir = loaded.resolve(loaded.config.out_dir), loaded.resolve(loaded.config.raw_dir)
    is_draft = loaded.config.prompt.template == DRAFT_TEMPLATE
    version = loaded.config.prompt.version
    found: dict[str, draft.Reading] = {}
    for source in manifest.stories:
        path = out_dir / source.id / define.DEFINITION
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        data.pop("source", None)
        paragraphs = story_paragraphs(source, raw_dir)
        found[source.id] = (
            draft.read_draft(draft.schema(version).model_validate(data), paragraphs)
            if is_draft
            else draft.read_sbf1(StructuralDefinition.model_validate(data), paragraphs)
        )
    return found


def report(sets: dict[str, dict[str, draft.Reading]], pairs: list[tuple[str, str]]) -> str:
    columns: list[tuple[str, dict[str, float], int]] = []
    for a, b in pairs:
        stories = sorted(set(sets[a]) & set(sets[b]))
        scores = [draft.agreement(sets[a][s], sets[b][s]) for s in stories]
        fields = {key: mean(score[key] for score in scores) for key in scores[0]} if scores else {}
        columns.append((f"{a} / {b}", fields, len(stories)))
    keys = list(dict.fromkeys(key for _, fields, _ in columns for key in fields))
    lines = [
        "# Blueprint format study: agreement between encodings",
        "",
        "Each cell is the average agreement over the stories both sets encoded, from 0% to "
        "100%. Positions match within 100 thousandths and scene breaks within 50. Reveals "
        "and details are matched both ways. SBF1's scene roles are folded into the draft's "
        "six, and its reveals are its major ones.",
        "",
        "| Field | " + " | ".join(f"{name} ({n})" for name, _, n in columns) + " |",
        "| --- |" + " --- |" * len(columns),
    ]
    for key in keys:
        cells = [f"{fields[key]:.0%}" if key in fields else "" for _, fields, _ in columns]
        lines.append(f"| {key} | " + " | ".join(cells) + " |")
    lines += ["", "## Per story", "", "| Story | " + " | ".join(sets) + " |"]
    lines.append("| --- |" + " --- |" * len(sets))
    for story in sorted({s for found in sets.values() for s in found}):
        cells = [
            f"{r.ending}; {draft.counts(r)}" if (r := found.get(story)) else ""
            for found in sets.values()
        ]
        lines.append(f"| {story} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def agree(args: argparse.Namespace) -> int:
    sets = {name: readings(Path(config)) for name, config in args.set}
    unknown = {name for pair in args.pair for name in pair} - set(sets)
    if unknown:
        print(f"nde blueprints: no set named {', '.join(sorted(unknown))}")
        return 2
    text = report(sets, [(a, b) for a, b in args.pair])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_text_lf(args.out, text)
    print(text, end="")
    return 0
