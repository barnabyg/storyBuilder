"""Construct an ordinary planning brief and a separate private outline."""

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import yaml
from pydantic import Field

from nde.blueprints.brief_core import DIRECT, load_core, marker_ids
from nde.blueprints.brief_local import DEVELOPMENT, Local, StudyInterruptedError, save
from nde.briefs import load_briefs
from nde.files import write_text_lf
from nde.llm.config import Strict
from nde.schema.brief import Brief, BriefContent

Text = Annotated[str, Field(pattern=r"\S")]
REVISED = 2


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


BACKWARDS = """Work backwards before writing the brief. First fill the private plan in order.
Derive the ending obligations, necessary climax, preceding reversal, motives and starting
circumstances. Name concrete prerequisites. Then walk forwards, testing causes and when
each actor could learn each needed fact. Fix gaps and list any unresolved conflicts
(empty list if none). Only then finalise the brief and chronological outline.
Respect viewpoint, protagonist change, timing and ending. Map every marker to an event.
Several markers may share an event. Keep labels and notes out of the brief and outline."""


class Plan(Strict):
    ending_obligations: Text
    required_climax: Text
    reversal: Text
    motivations: Text
    initial_circumstances: Text
    dependencies: list[Text] = Field(min_length=1)
    forward_causal_check: Text
    forward_knowledge_check: Text
    unresolved_conflicts: list[Text]


class Backwards(Strict):
    plan: Plan
    final: Mapped


class SimplePlan(Strict):
    ending: Text
    necessary_cause: Text
    knowledge: Text


class SimpleBackwards(Strict):
    plan: SimplePlan
    final: Mapped


SIMPLE = """Work backwards from the assigned ending. In one sentence each, identify the
ending, its necessary cause and how the deciding character knows enough to act.
Build one believable conflict around that cause. Remove dispensable twists, devices
and coincidences. Then write the brief and chronological outline. Map every marker
ID to an event. Keep the planning notes and marker labels out of the brief and outline."""


@dataclass(frozen=True)
class Construction:
    core: Path | None
    backwards: bool
    version: int


def generation_schema(core: dict[str, object] | None, *, backwards: bool) -> dict[str, Any]:
    if core is None:
        return Draft.model_json_schema()
    schema = (SimpleBackwards if backwards else Mapped).model_json_schema()
    mapped = schema["$defs"]["Mapped"] if backwards else schema
    keys = marker_ids(core)
    mapped["properties"]["mapping"] = {
        "type": "object",
        "properties": {key: {"$ref": "#/$defs/Correspondence"} for key in keys},
        "required": keys,
        "additionalProperties": False,
    }
    return schema


def generate(
    root: Path,
    seed: Seed,
    draw: int,
    core_path: Path | None = None,
    *,
    backwards: bool = False,
) -> Brief:
    return construct(root, seed, draw, Construction(core_path, backwards, 1))


def _publish(folder: Path, brief: Brief, *, resume: bool) -> None:
    dev = folder / "dev"
    dev.mkdir(exist_ok=resume)
    target = dev / f"{brief.id}.yaml"
    pending = target.with_suffix(".pending")
    write_text_lf(
        pending,
        yaml.safe_dump(brief.model_dump(mode="json"), allow_unicode=True, sort_keys=False),
    )
    if target.exists():
        backup = target.with_suffix(".interrupted")
        with backup.open("xb") as handle:
            handle.write(target.read_bytes())
    pending.replace(target)


def construct(root: Path, seed: Seed, draw: int, design: Construction) -> Brief:
    core_path, backwards, version = design.core, design.backwards, design.version
    if backwards and core_path is None:
        raise ValueError("Backwards construction requires an assigned core")
    inputs = seed.model_dump()
    method = "seed" if core_path is None else "direct"
    if backwards:
        method = "backwards"
    identity: dict[str, object] = {
        "version": version,
        "seed": inputs,
        "draw": draw,
        "method": method,
    }
    core = load_core(core_path) if core_path else None
    if core is not None:
        identity["core"] = core
    key = json.dumps(identity, sort_keys=True).encode()
    brief_id = f"brief-{int(hashlib.sha256(key).hexdigest()[:16], 16):02d}"
    folder = root / brief_id
    private = folder / "private"
    development = version == DEVELOPMENT
    private.mkdir(parents=True, exist_ok=development)
    save(private / "input.json", identity)
    try:
        local = Local(
            private,
            draw,
            normalize_ending=version >= REVISED,
            resume=development,
            generation_schema=generation_schema(core, backwards=backwards) if development else None,
        )
        if core is None or core_path is None:
            draft = local.ask("generate", COMMON + "\n" + json.dumps(inputs), Draft)
        else:
            save(
                private / "source.json",
                {"path": str(core_path), "sbf": core_path.read_text(encoding="utf-8")},
            )
            planning = SIMPLE if version >= REVISED else BACKWARDS
            instruction = planning if backwards else DIRECT
            prompt = "\n".join([COMMON, instruction, json.dumps(inputs), json.dumps(core)])
            if backwards:
                result = local.ask(
                    "generate", prompt, SimpleBackwards if version >= REVISED else Backwards
                )
                save(private / "plan.json", result.plan.model_dump())
                mapped = result.final
            else:
                mapped = local.ask("generate", prompt, Mapped)
            mapped.check_mapping(core)
            save(private / "construction.json", mapped.model_dump(exclude={"brief", "outline"}))
            draft = mapped
        brief = Brief(id=brief_id, split="dev", **draft.brief.model_dump())
        save(private / "outline.json", draft.outline.model_dump())
        _publish(folder, brief, resume=development)
        return load_briefs(folder)[brief_id]
    except StudyInterruptedError:
        raise
    except Exception as error:
        save(private / "failure.json", {"error": str(error)})
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed", type=Path, help="JSON containing only genre, theme and setting")
    parser.add_argument("output", type=Path)
    parser.add_argument("--draw", type=int, default=2400, action="store")
    parser.add_argument("--core", type=Path, help="Assigned SBF1 core for direct construction")
    parser.add_argument(
        "--backwards", action="store_true", help="Derive prerequisites from the core ending first"
    )
    args = parser.parse_args()
    if args.backwards and not args.core:
        parser.error("--backwards requires --core")
    seed = Seed.model_validate_json(args.seed.read_bytes())
    print(generate(args.output, seed, args.draw, args.core, backwards=args.backwards).id)


if __name__ == "__main__":
    main()
