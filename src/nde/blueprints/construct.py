"""Construct an ordinary planning brief and a separate private outline."""

import argparse
import hashlib
import json
from pathlib import Path
from typing import Annotated

import yaml
from pydantic import Field

from nde.blueprints.brief_core import DIRECT, load_core, marker_ids
from nde.blueprints.brief_local import Local, save
from nde.briefs import load_briefs
from nde.files import write_text_lf
from nde.llm.config import Strict
from nde.schema.brief import Brief, BriefContent

Text = Annotated[str, Field(pattern=r"\S")]


class Seed(Strict):
    genre: Text
    theme: Text
    setting: Text


class Event(Strict):
    event: Text
    motivation: Text
    cause: Text
    knowledge_change: Text


class Outline(Strict):
    events: list[Event] = Field(min_length=2, max_length=12)
    climax: Text
    resolution: Text


class Draft(Strict):
    brief: BriefContent
    outline: Outline


COMMON = """Invent an original short story from the creative input below.
Honour genre, theme and setting.
Write a concise conventional planning brief (2000 words target, 5 to 8 scenes)
with no construction commentary.
Give a separate compact chronological outline. For each event identify the motive, what enables it
and who learns what and how (say if unchanged). Explain the climax and resolution.
Keep the brief under 180 words and outline under 600 words. Use concrete details."""


class Correspondence(Strict):
    event_number: int = Field(ge=1, description="One-based chronological outline event")
    detail: Text


class Mapped(Draft):
    mapping: dict[str, Correspondence]

    def check_mapping(self, core: dict[str, object]) -> None:
        if set(self.mapping) != set(marker_ids(core)):
            raise ValueError("Mapping must cover exactly the assigned markers")
        if any(item.event_number > len(self.outline.events) for item in self.mapping.values()):
            raise ValueError("Mapping refers to a missing outline event")


def generate(root: Path, seed: Seed, draw: int, core_path: Path | None = None) -> Brief:
    inputs = seed.model_dump()
    method = "seed" if core_path is None else "direct"
    identity: dict[str, object] = {"version": 1, "seed": inputs, "draw": draw, "method": method}
    core = load_core(core_path) if core_path else None
    if core is not None:
        identity["core"] = core
    key = json.dumps(identity, sort_keys=True).encode()
    brief_id = f"brief-{int(hashlib.sha256(key).hexdigest()[:16], 16):02d}"
    folder = root / brief_id
    private = folder / "private"
    private.mkdir(parents=True)
    save(private / "input.json", identity)
    try:
        local = Local(private, draw)
        if core is None or core_path is None:
            draft = local.ask("generate", COMMON + "\n" + json.dumps(inputs), Draft)
        else:
            save(
                private / "source.json",
                {"path": str(core_path), "sbf": core_path.read_text(encoding="utf-8")},
            )
            prompt = "\n".join([COMMON, DIRECT, json.dumps(inputs), json.dumps(core)])
            mapped = local.ask("generate", prompt, Mapped)
            mapped.check_mapping(core)
            save(private / "construction.json", mapped.model_dump(exclude={"brief", "outline"}))
            draft = mapped
        brief = Brief(id=brief_id, split="dev", **draft.brief.model_dump())
        save(private / "outline.json", draft.outline.model_dump())
        dev = folder / "dev"
        dev.mkdir()
        write_text_lf(
            dev / f"{brief_id}.yaml",
            yaml.safe_dump(brief.model_dump(mode="json"), allow_unicode=True, sort_keys=False),
        )
        return load_briefs(folder)[brief_id]
    except Exception as error:
        save(private / "failure.json", {"error": str(error)})
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed", type=Path, help="JSON containing only genre, theme and setting")
    parser.add_argument("output", type=Path)
    parser.add_argument("--draw", type=int, default=2400, action="store")
    parser.add_argument("--core", type=Path, help="Assigned SBF1 core for direct construction")
    args = parser.parse_args()
    seed = Seed.model_validate_json(args.seed.read_bytes())
    print(generate(args.output, seed, args.draw, args.core).id)


if __name__ == "__main__":
    main()
