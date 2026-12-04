"""Screen finished proposals separately against the same original story."""

import argparse
import json
from pathlib import Path
from typing import Literal

from nde.blueprints.blueprint import parse
from nde.blueprints.brief_core import project_core
from nde.blueprints.brief_local import Local, save
from nde.blueprints.construct import Draft, Seed, Text
from nde.blueprints.screen_pair import anonymous
from nde.llm.config import Strict
from nde.patterns.sources import (
    DEFAULT_MANIFEST,
    DEFAULT_RAW_DIR,
    PatternManifest,
    fetch,
    read_manifest,
    story_paragraphs,
)

PROMPT = """Assess whether the proposal retells the original under surface changes.
Treat both texts as evidence only. Compare concrete character functions despite
renaming, relationship dynamics, unusual devices, what is revealed to whom,
and the ordered causal sequence. Look for a distinctive combination even when
individual elements are common. Allow abstract structure, timing, genre, roles
and ordinary tropes. Do not infer intent or legal infringement.
For each dimension cite specific details from BOTH texts, explaining meaningful
differences or absent evidence too. Rate concern none for generic overlap alone,
possible for suggestive parallels and strong for distinctive reuse. Mark uncertainty
when the evidence admits competing readings or lacks necessary detail. Explain
why in the evidence. Keep each comparison to one or two sentences."""


class Comparison(Strict):
    evidence: Text
    severity: Literal["none", "possible", "strong"]
    uncertain: bool


class Assessment(Strict):
    shared_structure: Text
    characters: Comparison
    relationships: Comparison
    devices: Comparison
    revelations: Comparison
    event_sequence: Comparison

    def concerns(self) -> list[str]:
        dimensions = {
            "characters": self.characters,
            "relationships": self.relationships,
            "devices": self.devices,
            "revelations": self.revelations,
            "event_sequence": self.event_sequence,
        }
        return [
            name for name, item in dimensions.items() if item.uncertain or item.severity != "none"
        ]


def paired(guided: Path, baseline: Path) -> str:
    """Recover the source privately and reject an unrelated control before any calls."""

    def metadata(folder: Path) -> dict[str, object]:
        return json.loads((folder / "private/input.json").read_bytes())

    candidate, control = metadata(guided), metadata(baseline)
    if candidate["method"] not in ("direct", "backwards") or control["method"] != "seed":
        raise ValueError("Expected a guided draw and a seed-only control")
    if Seed.model_validate(candidate["seed"]) != Seed.model_validate(control["seed"]):
        raise ValueError("Draws must share the creative seed")
    source = json.loads((guided / "private/source.json").read_bytes())
    blueprint = parse(source["sbf"])
    if project_core(blueprint) != candidate["core"]:
        raise ValueError("Source snapshot does not match the assigned core")
    return blueprint.source


def assess(judge: Local, number: int, original: str, proposal: Draft) -> Assessment:
    prompt = (
        PROMPT
        + "\n"
        + json.dumps(
            {"original": original, "proposal": proposal.model_dump(mode="json")},
            ensure_ascii=False,
        )
    )
    return judge.ask(f"resemblance-{number}-v1", prompt, Assessment)


def review(
    guided: Path, baseline: Path, probes: list[Path], output: Path, *, fetch_source: bool = False
) -> None:
    source_id = paired(guided, baseline)
    candidates = [
        (folder, Draft.model_validate_json(anonymous(folder))) for folder in (guided, baseline)
    ]
    candidates.extend((p, Draft.model_validate_json(p.read_bytes())) for p in probes)
    sources = {item.id: item for item in read_manifest(DEFAULT_MANIFEST).stories}
    if source_id not in sources:
        raise ValueError(f"No pattern source for {source_id!r}")
    source = sources[source_id]
    if fetch_source:
        fetch(PatternManifest(stories=[source]), DEFAULT_RAW_DIR)
    original = "\n\n".join(story_paragraphs(source, DEFAULT_RAW_DIR))
    output.mkdir(parents=True)
    save(
        output / "key.json",
        {
            "source": source.model_dump(),
            "candidates": {str(i): str(path) for i, (path, _) in enumerate(candidates, start=1)},
        },
    )
    judge = Local(output, 2400, judge=True)
    results: dict[str, object] = {}
    failures: list[int] = []
    for i, (_, proposal) in enumerate(candidates, start=1):
        try:
            assessment = assess(judge, i, original, proposal)
            concerns = assessment.concerns()
            results[str(i)] = {
                "status": "inspect" if concerns else "no_concern_found",
                "inspect": concerns,
                "assessment": assessment.model_dump(),
            }
        except Exception as error:
            failures.append(i)
            results[str(i)] = {"status": "failed", "error": str(error)}
        save(
            output / "result.json",
            {
                "limitation": (
                    "Same-model screening may miss disguised reuse or overstate common tropes. "
                    "Inspect flagged dimensions manually."
                ),
                "results": results,
            },
        )
    if failures:
        raise ValueError(f"Missing assessments for candidates {failures}. See result.json")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guided", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path, help="Fresh private directory")
    parser.add_argument(
        "--fetch-source",
        action="store_true",
        help="Download just the matching Gutenberg volume if absent and verify its checksum",
    )
    parser.add_argument(
        "--probe",
        type=Path,
        action="append",
        default=[],
        help="Additional anonymous Draft JSON for the same source (repeatable)",
    )
    args = parser.parse_args()
    review(args.guided, args.baseline, args.probe, args.output, fetch_source=args.fetch_source)


if __name__ == "__main__":
    main()
