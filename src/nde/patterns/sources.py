"""The pattern pilot's source stories: where each comes from and how its text is cut.

Each story is a line range inside a checksummed Project Gutenberg file, so the exact
text can be rebuilt from the manifest. Sources are fetched once into a local folder
that git ignores; nothing in this module runs or imports a fetched file.
"""

import hashlib
import time
import urllib.request
from pathlib import Path

import yaml
from pydantic import Field, ValidationError, model_validator

from nde.llm.config import Strict
from nde.stories.normalise import normalise

DEFAULT_MANIFEST = Path("data/manifest.patterns.yaml")
DEFAULT_RAW_DIR = Path(".nde/pattern-sources/raw")
# A generic client name: no personal details go to the source's host.
USER_AGENT = "storybuilder-research/0.1"
# Short lines with no closing punctuation at the top of a story are headings.
_HEADING_WORDS = 12


class SourceError(Exception):
    """A source is missing, changed, or cannot be cut as its manifest says."""


class PatternSource(Strict):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    author: str = Field(min_length=1)
    published: int
    kind: str = Field(min_length=1)
    ebook: int
    source: str = Field(min_length=1)
    licence_basis: str = Field(min_length=1)
    sha256: str = Field(min_length=64, max_length=64)
    # 1-based lines after LF normalisation: the heading, and the first line after the story.
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=2)

    @model_validator(mode="after")
    def _range_is_ordered(self) -> "PatternSource":
        if self.end_line <= self.start_line + 1:
            raise ValueError(f"{self.id}: end_line must come after start_line")
        return self

    @property
    def file_name(self) -> str:
        return f"pg{self.ebook}.txt"


class PatternManifest(Strict):
    stories: list[PatternSource] = Field(min_length=1)

    @model_validator(mode="after")
    def _ids_are_unique(self) -> "PatternManifest":
        ids = [story.id for story in self.stories]
        if len(set(ids)) != len(ids):
            raise ValueError("story ids must be unique")
        return self


def read_manifest(path: Path) -> PatternManifest:
    try:
        return PatternManifest.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, ValidationError) as error:
        raise SourceError(f"cannot read pattern manifest {path}: {error}") from error


def _checked_bytes(source: PatternSource, raw_dir: Path) -> bytes:
    path = raw_dir / source.file_name
    try:
        data = path.read_bytes()
    except OSError as error:
        raise SourceError(f"{source.id}: {path} is missing; run `nde patterns fetch`") from error
    digest = hashlib.sha256(data).hexdigest()
    if digest != source.sha256:
        raise SourceError(f"{source.id}: {path} has SHA-256 {digest}, not {source.sha256}")
    return data


def _is_heading(paragraph: str) -> bool:
    return len(paragraph.split()) <= _HEADING_WORDS and not paragraph.rstrip().endswith(
        (".", "!", "?", '"', "'", "\u201d", "\u2019")
    )


def story_paragraphs(source: PatternSource, raw_dir: Path) -> list[str]:
    """The story's paragraphs: the line range, unwrapped, without leading headings."""
    lines = _checked_bytes(source, raw_dir).decode("utf-8").replace("\r\n", "\n").split("\n")
    if source.end_line > len(lines) + 1:
        raise SourceError(f"{source.id}: the source has only {len(lines)} lines")
    body = "\n".join(lines[source.start_line : source.end_line - 1])
    paragraphs = [" ".join(block.split()) for block in body.split("\n\n") if block.strip()]
    while paragraphs and _is_heading(paragraphs[0]):
        paragraphs.pop(0)
    text = normalise("\n\n".join(paragraphs))
    result = [paragraph.strip() for paragraph in text.split("\n\n") if paragraph.strip()]
    if not result:
        raise SourceError(
            f"{source.id}: no story text in lines {source.start_line}-{source.end_line}"
        )
    return result


def fetch(manifest: PatternManifest, raw_dir: Path, *, delay_s: float = 2.0) -> list[str]:
    """Download each missing source file once and check it; returns what was fetched."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    fetched: list[str] = []
    seen: set[str] = set()
    for source in manifest.stories:
        path = raw_dir / source.file_name
        if path.exists() or source.file_name in seen:
            _checked_bytes(source, raw_dir)
            continue
        if not source.source.startswith("https://"):
            raise SourceError(f"{source.id}: only https sources are fetched")
        request = urllib.request.Request(source.source, headers={"User-Agent": USER_AGENT})  # noqa: S310 - https only, checked above
        with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 - https only
            path.write_bytes(response.read())
        seen.add(source.file_name)
        fetched.append(source.file_name)
        _checked_bytes(source, raw_dir)
        time.sleep(delay_s)
    return fetched
