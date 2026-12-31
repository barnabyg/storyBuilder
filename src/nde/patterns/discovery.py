"""Rebuild and screen the reviewed discovery texts before encoding."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import httpx
import yaml
from pydantic import Field, TypeAdapter

from nde.blueprints.draft import bounded
from nde.files import write_text_lf
from nde.llm.config import Strict
from nde.llm.structured import with_schema_instruction
from nde.patterns.sources import (
    PatternManifest,
    PatternSource,
    SourceError,
    fetch,
    read_manifest,
    story_paragraphs,
)
from nde.patterns.structure import render_numbered
from nde.runs.prompts import PromptTemplate, load_template

MANIFEST = Path("data/manifest.discovery.yaml")
REVIEW = Path("data/manifest.discovery-review.yaml")
REPORT = Path(".nde/discovery/report.json")
OUTPUT_TOKENS = 24_000
CONTEXT = 65_536
EDITORIAL = re.compile(
    r"project gutenberg|gutenberg\.org|\[(?:illustration|picture|transcriber)|"
    r"^(?:table of contents|transcriber.s notes?|start: full license)$",
    re.I | re.M,
)


class Review(Strict):
    edition: str = Field(min_length=1)
    translator: str = Field(min_length=1)
    selection: str = Field(min_length=1)
    text_sha256: str = Field(pattern="^[0-9a-f]{64}$")


def reviews(path: Path, manifest: PatternManifest) -> dict[str, Review]:
    try:
        rows = TypeAdapter(dict[str, Review]).validate_python(
            yaml.safe_load(path.read_text(encoding="utf-8"))
        )
    except (ValueError, yaml.YAMLError) as error:
        raise SourceError(f"invalid discovery reviews: {error}") from error
    if rows.keys() != {s.id for s in manifest.stories}:
        raise SourceError("review IDs must match the manifest exactly")
    return rows


def _value(response: httpx.Response) -> int:
    value = response.raise_for_status().json()["value"]
    if type(value) is not int or value <= 0:
        raise ValueError("expected a positive token count")
    return value


def _tokens(
    client: httpx.Client, template: PromptTemplate, source: PatternSource, paragraphs: list[str]
) -> int:
    prompt = template.render(
        {"title": source.title, "author": source.author, "story": render_numbered(paragraphs)}
    )
    messages = with_schema_instruction(prompt, bounded(len(paragraphs), template.version))
    # Match the framing allowance in KoboldThinkingClient. No generation request.
    return sum(
        _value(client.post("tokencount", json={"prompt": m["content"]})) + 32 for m in messages
    )


def _screen(text: str, review: Review) -> list[str]:
    reasons: list[str] = []
    if hashlib.sha256(text.encode()).hexdigest() != review.text_sha256:
        reasons.append("incomplete or changed extraction against reviewed text")
    if not text.rstrip("\"' )]}_*").endswith((".", "!", "?", "…")):
        reasons.append("possibly incomplete final sentence")
    if EDITORIAL.search(text):
        reasons.append("editorial material or boilerplate")
    return reasons


@dataclass(frozen=True)
class Screening:
    report: Path
    version: int


def audit(
    manifest: PatternManifest,
    evidence: dict[str, Review],
    raw: Path,
    client: httpx.Client,
    screening: Screening,
) -> int:
    report = screening.report
    template = load_template(Path("prompts"), "blueprint_draft", screening.version)
    try:
        limit = min(CONTEXT, _value(client.get("true_max_context_length")))
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as error:
        raise SourceError(f"cannot read local KoboldCpp context: {error}") from error
    seen: dict[str, str] = {}
    failed: dict[str, str] = {}
    rows: list[dict[str, object]] = []
    excluded = 0
    for source in manifest.stories:
        reasons: list[str] = []
        row: dict[str, object] = {"id": source.id, "exclusions": reasons}
        rows.append(row)
        try:
            if source.file_name in failed:
                raise SourceError(failed[source.file_name])
            fetch(PatternManifest(stories=[source]), raw)
            paragraphs = story_paragraphs(source, raw)
            text = "\n\n".join(paragraphs)
            reasons.extend(_screen(text, evidence[source.id]))
            key = "".join(c for c in text.casefold() if c.isalnum())
            if key in seen:
                reasons.append(f"duplicate of {seen[key]}")
            tokens = _tokens(client, template, source, paragraphs)
            row.update(words=len(text.split()), paragraphs=len(paragraphs), prompt_tokens=tokens)
            if tokens + OUTPUT_TOKENS > limit:
                reasons.append("insufficient context for prompt and output")
            if not reasons:
                seen[key] = source.id
        except (SourceError, OSError, ValueError, KeyError, TypeError, httpx.HTTPError) as error:
            reasons.append(str(error))
            if not (raw / source.file_name).exists():
                failed[source.file_name] = str(error)
        if reasons:
            excluded += 1
            print(f"excluded {source.id}: {', '.join(reasons)}")
    report.parent.mkdir(parents=True, exist_ok=True)
    result = {"context": limit, "output_tokens": OUTPUT_TOKENS, "stories": rows}
    write_text_lf(report, json.dumps(result, indent=2) + "\n")
    print(f"{len(rows) - excluded} accepted, {excluded} excluded. See {report}")
    return int(bool(excluded))


def prepare(
    manifest_path: Path, review_path: Path, raw: Path, report: Path, version: int = 2
) -> int:
    manifest = read_manifest(manifest_path)
    evidence = reviews(review_path, manifest)
    with httpx.Client(
        base_url="http://localhost:5001/api/extra/", timeout=120, trust_env=False
    ) as client:
        return audit(manifest, evidence, raw, client, Screening(report, version))
