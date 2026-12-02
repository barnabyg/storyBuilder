"""Running the structural definitions: one model call per story, cached, costed and capped.

`nde patterns define CONFIG` maps every story in the config's manifest that has no
saved definition yet, saving each as soon as it is valid, so a run stopped at its
budget cap picks up where it left off. Identical calls come from the response cache.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, ValidationError

from nde.files import write_text_lf
from nde.llm.cache import ResponseCache
from nde.llm.config import ModelBinding, ProviderConfig, Strict
from nde.llm.gateway import Gateway, Prompt
from nde.llm.ledger import BudgetExceededError, CostLedger, Price, Pricing
from nde.llm.structured import StructuredOutputError
from nde.patterns.sources import PatternSource, read_manifest, story_paragraphs
from nde.patterns.structure import StructuralDefinition, bounded, render_numbered
from nde.runs.config import BudgetConfig, ConfigError, PromptRef
from nde.runs.prompts import PromptTemplate, load_template
from nde.runs.state import Attribution, call_record

DEFINITION = "definition.json"
CALLS = "calls.jsonl"


class DefineConfig(Strict):
    seed: int
    # Paths relative to this config file.
    prompts_dir: str = "../../prompts"
    manifest: str
    raw_dir: str
    out_dir: str
    providers: dict[str, ProviderConfig]
    analyst: ModelBinding
    prompt: PromptRef = Field(
        default_factory=lambda: PromptRef(template="pattern_structure", version=1)
    )
    prices: dict[str, Price]
    budget: BudgetConfig
    max_repairs: int = Field(default=2, ge=0)


@dataclass(frozen=True)
class LoadedDefine:
    path: Path
    config: DefineConfig

    def resolve(self, value: str) -> Path:
        return (self.path.parent / value).resolve()


def load(path: Path) -> LoadedDefine:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return LoadedDefine(path, DefineConfig.model_validate(raw))
    except (OSError, ValueError, ValidationError) as error:
        raise ConfigError(f"cannot read {path}: {error}") from error


@dataclass(frozen=True)
class DefineOptions:
    environ: dict[str, str]
    cache: Path
    ledger: Path


def gateway_for(loaded: LoadedDefine, options: DefineOptions) -> Gateway:
    config = loaded.config
    return Gateway(
        config.providers,
        environ=options.environ,
        cache=ResponseCache(options.cache),
        pricing=Pricing(config.prices, config.budget.assumed_output_tokens),
        ledger=CostLedger(
            options.ledger,
            per_run_usd=config.budget.per_run_usd,
            per_day_usd=config.budget.per_day_usd,
        ),
    )


@dataclass(frozen=True)
class Analyst:
    """The model, prompt and settings every definition call uses."""

    binding: ModelBinding
    template: PromptTemplate
    seed: int
    max_repairs: int


# A schema for a story with this many paragraphs: `bounded` for structural definitions,
# or another, such as the draft blueprint format's (nde.blueprints.draft).
type Schema[T: BaseModel] = Callable[[int], type[T]]


def define_one(
    gateway: Gateway, analyst: Analyst, story: tuple[str, str, list[str]]
) -> tuple[StructuralDefinition, list[dict[str, object]]]:
    """One story's structural definition and the records of every call it took."""
    return define_with(gateway, analyst, story, bounded)


def define_with[T: BaseModel](
    gateway: Gateway,
    analyst: Analyst,
    story: tuple[str, str, list[str]],
    schema: Schema[T],
) -> tuple[T, list[dict[str, object]]]:
    """One story's definition and the records of every call it took."""
    title, author, paragraphs = story
    prompt = Prompt(
        analyst.template.name,
        analyst.template.version,
        analyst.template.render(
            {"title": title, "author": author, "story": render_numbered(paragraphs)}
        ),
    )
    first = len(gateway.history)
    try:
        result = gateway.structured(
            analyst.binding,
            prompt,
            schema(len(paragraphs)),
            seed=analyst.seed,
            max_repairs=analyst.max_repairs,
        )
    finally:
        records = [
            call_record(
                gateway, Attribution(call=f"define/{title}", repetition=0), n, c
            ).model_dump(mode="json")
            for n, c in enumerate(gateway.history[first:])
        ]
    return result.value, records


@dataclass
class DefineReport:
    written: list[str]
    skipped: list[str]
    failed: dict[str, str]
    stopped: str | None = None


def run(
    loaded: LoadedDefine, options: DefineOptions, schema: Schema[BaseModel] = bounded
) -> DefineReport:
    config = loaded.config
    manifest = read_manifest(loaded.resolve(config.manifest))
    raw_dir, out_dir = loaded.resolve(config.raw_dir), loaded.resolve(config.out_dir)
    template = load_template(
        loaded.resolve(config.prompts_dir), config.prompt.template, config.prompt.version
    )
    gateway = gateway_for(loaded, options)
    analyst = Analyst(config.analyst, template, config.seed, config.max_repairs)
    try:
        return _define_all(gateway, analyst, manifest.stories, (raw_dir, out_dir), schema)
    finally:
        gateway.close()


def _define_all(
    gateway: Gateway,
    analyst: Analyst,
    sources: list[PatternSource],
    folders: tuple[Path, Path],
    schema: Schema[BaseModel],
) -> DefineReport:
    raw_dir, out_dir = folders
    report = DefineReport([], [], {})
    for source in sources:
        folder = out_dir / source.id
        if (folder / DEFINITION).is_file():
            report.skipped.append(source.id)
            continue
        try:
            definition, records = define_with(
                gateway,
                analyst,
                (source.title, source.author, story_paragraphs(source, raw_dir)),
                schema,
            )
        except BudgetExceededError as error:
            report.stopped = str(error)
            break
        except StructuredOutputError as error:
            report.failed[source.id] = "; ".join(error.errors)
            continue
        save(folder, source, definition, records)
        report.written.append(source.id)
    return report


def save(
    folder: Path,
    source: PatternSource | None,
    definition: BaseModel,
    records: list[dict[str, object]],
) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    data = definition.model_dump(mode="json")
    if source is not None:
        data = {"source": source.model_dump(mode="json"), **data}
    write_text_lf(folder / DEFINITION, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    write_text_lf(folder / CALLS, "".join(json.dumps(record) + "\n" for record in records))


def read_definition(folder: Path) -> StructuralDefinition:
    data = json.loads((folder / DEFINITION).read_text(encoding="utf-8"))
    data.pop("source", None)
    return StructuralDefinition.model_validate(data)


def spent(out_dir: Path) -> float:
    """New spend recorded across every saved definition's calls, cache hits excluded."""
    total = 0.0
    for path in out_dir.glob(f"*/{CALLS}"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line:
                total += float(json.loads(line)["cost_usd"])
    return total
