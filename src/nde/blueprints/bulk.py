"""Checkpoint local draft encodings by publishing complete story directories atomically."""

import hashlib
import json
import os
import re
import sys
import time
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import mkdtemp
from threading import TIMEOUT_MAX, Timer
from uuid import uuid4

from nde.blueprints import draft
from nde.files import write_text_lf
from nde.llm.errors import ProviderError
from nde.llm.gateway import Gateway
from nde.llm.structured import StructuredOutputError
from nde.patterns import define
from nde.patterns.sources import (
    PatternManifest,
    PatternSource,
    SourceError,
    read_manifest,
    story_paragraphs,
)
from nde.runs.config import ConfigError
from nde.runs.prompts import PromptTemplate, load_template


def _hash(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _json(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def _expire() -> None:
    # A stalled HTTP read can outlive an inactivity timeout. This CLI starts no children.
    try:
        print(
            "Batch wall limit reached. Resume with the same command.", file=sys.stderr, flush=True
        )
    finally:
        os._exit(124)


@contextmanager
def deadline(seconds: int) -> Generator[None]:
    if not 0 < seconds <= TIMEOUT_MAX:
        raise ConfigError("--batch-seconds must be positive and within the platform timer range")
    timer = Timer(seconds, _expire)
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        timer.cancel()
        timer.join()


def _initialise(root: Path, identity: str) -> None:
    header = root / "batch.json"
    if not header.exists():
        root.mkdir(parents=True, exist_ok=True)
        if any(root.iterdir()):
            raise ConfigError(
                f"{root} contains legacy or unrelated files. Choose a fresh directory"
            )
        # Stage beside the root so an interrupted header write leaves an empty, usable root.
        temp = root.with_name(f".batch-{uuid4().hex}")
        write_text_lf(temp, identity)
        header.hardlink_to(temp)
        temp.unlink()
    if header.read_text(encoding="utf-8") != identity:
        raise ConfigError(
            f"batch identity changed in {root}. Restore inputs or choose a fresh directory"
        )
    (root / ".attempts").mkdir(exist_ok=True)


def _receipt(folder: Path, batch: str, paragraphs: list[str]) -> str:
    return _json(
        {
            "batch_sha256": batch,
            "paragraphs_sha256": _hash(_json(paragraphs).encode()),
            "definition_sha256": _hash((folder / define.DEFINITION).read_bytes()),
            "calls_sha256": _hash((folder / define.CALLS).read_bytes()),
        }
    )


def verify_saved(folder: Path, batch: str, paragraphs: list[str], version: int) -> None:
    try:
        if (folder / "receipt.json").read_text(encoding="utf-8") != _receipt(
            folder, batch, paragraphs
        ):
            raise ValueError("receipt mismatch")
        data = json.loads((folder / define.DEFINITION).read_text(encoding="utf-8"))
        data.pop("source")
        draft.bounded(len(paragraphs), version).model_validate(data)
    except (OSError, ValueError, KeyError) as error:
        raise ConfigError(
            f"cannot verify {folder}. Preserve it outside the batch and resume: {error}"
        ) from error


@dataclass(frozen=True)
class Batch:
    root: Path
    raw: Path
    digest: str
    analyst: define.Analyst

    def encode(self, gateway: Gateway, source: PatternSource, paragraphs: list[str]) -> None:
        definition, records = define.define_with(
            gateway,
            self.analyst,
            (source.title, source.author, paragraphs),
            lambda n: draft.bounded(n, self.analyst.template.version),
        )
        if any(row["reported_model"] != self.analyst.binding.model for row in records):
            raise ConfigError(f"{source.id}: server returned a different model. Check KoboldCpp")
        stage = Path(mkdtemp(dir=self.root / ".attempts"))
        define.save(stage, source, definition, records)
        write_text_lf(stage / "receipt.json", _receipt(stage, self.digest, paragraphs))
        stage.rename(self.root / source.id)


def offline_identity(
    cfg: define.DefineConfig, template: PromptTemplate, manifest: PatternManifest
) -> dict[str, object]:
    """Batch inputs that can be verified without resolving a live endpoint."""
    return {
        "version": 1,
        "config": cfg.model_dump(mode="json"),
        "prompt_sha256": template.sha256,
        "schema_sha256": _hash(_json(draft.schema(template.version).model_json_schema()).encode()),
        "sources": manifest.model_dump(mode="json"),
    }


def _prepare(
    loaded: define.LoadedDefine, options: define.DefineOptions, root: Path
) -> tuple[Batch, list[PatternSource]]:
    cfg = loaded.config
    provider = cfg.providers.get(cfg.analyst.provider)
    price = cfg.prices.get(cfg.analyst.label)
    if (
        provider is None
        or provider.api != "kobold-thinking"
        or price is None
        or price.cost(1, 1) != 0
        or cfg.budget.per_run_usd != 0
    ):
        raise ConfigError("batch mode requires zero-priced KoboldCpp and a zero run budget")
    template = load_template(
        loaded.resolve(cfg.prompts_dir), cfg.prompt.template, cfg.prompt.version
    )
    manifest = read_manifest(loaded.resolve(cfg.manifest))
    ids = [s.id.casefold() for s in manifest.stories]
    if len(set(ids)) != len(ids) or any(
        not re.fullmatch(r"[a-z0-9_][a-z0-9_.-]*[a-z0-9_-]|[a-z0-9_]", s) or s == "batch.json"
        for s in ids
    ):
        raise ConfigError("batch needs distinct, portable story directory names")
    identity = _json(
        {
            **offline_identity(cfg, template, manifest),
            "endpoint_sha256": _hash(provider.resolved_base_url(options.environ).encode()),
        }
    )
    _initialise(root, identity)
    analyst = define.Analyst(cfg.analyst, template, cfg.seed, cfg.max_repairs)
    return Batch(
        root, loaded.resolve(cfg.raw_dir), _hash(identity.encode()), analyst
    ), manifest.stories


def _attempt(batch: Batch, gateway: Gateway, source: PatternSource) -> bool:
    started = time.monotonic()
    gateway.history.clear()
    error = None
    try:
        paragraphs = story_paragraphs(source, batch.raw)
        batch.encode(gateway, source, paragraphs)
    except (SourceError, ProviderError, StructuredOutputError) as exc:
        error = str(exc)
    repairs = max(0, len(gateway.history) - 1)
    retries = sum(c.retries for c in gateway.history)
    record = {
        "story": source.id,
        "error": error,
        "repairs": repairs,
        "completed_call_retries": retries,
        "seconds": time.monotonic() - started,
    }
    log = batch.root / ".attempts" / f"{time.time_ns()}.json"
    temp = log.with_suffix(".partial")
    write_text_lf(temp, _json(record))
    temp.rename(log)
    status = f"failed {error}" if error is not None else "saved"
    print(f"{source.id} {status}, repairs {repairs}, completed call retries {retries}", flush=True)
    return error is None


def run(
    loaded: define.LoadedDefine, options: define.DefineOptions, root: Path, max_new: int | None
) -> int:
    if max_new is not None and max_new <= 0:
        raise ConfigError("--max-new must be positive")
    batch, sources = _prepare(loaded, options, root)
    pending: list[PatternSource] = []
    for source in sources:
        folder = root / source.id
        if folder.exists():
            verify_saved(
                folder,
                batch.digest,
                story_paragraphs(source, batch.raw),
                batch.analyst.template.version,
            )
        else:
            pending.append(source)
    saved = len(sources) - len(pending)
    print(f"{saved}/{len(sources)} verified, {len(pending)} pending", flush=True)
    gateway = define.gateway_for(loaded, options)
    # An exhausted invalid response must be retryable on a later invocation.
    gateway.cache_mode = "bypass"
    failed = 0
    started = time.monotonic()
    try:
        for index, source in enumerate(pending[:max_new], 1):
            print(f"Encoding {source.id}", flush=True)
            if not _attempt(batch, gateway, source):
                failed += 1
            remaining = len(pending) - index
            eta = (time.monotonic() - started) * remaining / index
            print(
                f"{saved + index - failed}/{len(sources)} saved, {failed} failed, "
                f"{remaining} pending, ETA {eta:.0f}s",
                flush=True,
            )
    finally:
        gateway.close()
    return int(bool(failed))
