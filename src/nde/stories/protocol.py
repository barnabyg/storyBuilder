"""Registered runs: the one way a development-only pipeline may write on held-out briefs.

The continuity, layered and planted-damage pipelines refuse held-out briefs, so
nobody tunes them on the test set by accident. A thesis test still has to run on
held-out briefs. It does so only under a run protocol that is committed before
any story exists and that fixes:

- the exact story config, by checksum, and the exact held-out briefs it runs;
- the exact judge config, by checksum, the batch name and its shuffle seed;
- the decision rule: which condition must win how many of the pairs.

A story config opts in by naming its protocol in `stories.protocol`. Preparation
then refuses the run unless the protocol is committed and unchanged in git, the
config on disk matches the registered checksum, and the briefs match exactly.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError

from nde.files import checksum_lf
from nde.gitinfo import git
from nde.llm.config import Strict
from nde.runs.config import ConfigError
from nde.schema.brief import Brief


class RunProtocol(Strict):
    version: Literal["1"] = "1"
    id: str = Field(min_length=1)
    registered: str = Field(min_length=1, description="the date it was committed")
    # Paths relative to the repository root, and the LF checksums of those files.
    story_config: str
    story_config_sha256: str
    judge_config: str
    judge_config_sha256: str
    # The judges whose verdicts count, as PROVIDER/MODEL.
    judges: list[str] = Field(min_length=1)
    split: Literal["test"]
    briefs: list[str] = Field(min_length=1)
    batch: str = Field(min_length=1)
    batch_seed: int
    conditions: list[str] = Field(min_length=2, max_length=2)
    # The decision rule: `winner` passes with at least `min_wins` judged wins.
    winner: str
    min_wins: int = Field(ge=1)
    rule: str = Field(min_length=1, description="the rule in words")
    owner_decisions: list[str] = Field(min_length=1)


def load_protocol(path: Path) -> RunProtocol:
    try:
        return RunProtocol.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, ValidationError) as error:
        raise ConfigError(f"cannot read run protocol {path}: {error}") from error


def file_checksum(path: Path) -> str:
    return checksum_lf(path.read_bytes())


def require_committed(path: Path) -> None:
    """Refuse unless `path` is tracked by git and has no uncommitted changes."""
    folder = path.resolve().parent
    name = path.name
    if git(["ls-files", "--error-unmatch", name], folder) is None:
        raise ConfigError(f"run protocol {path} is not committed to git")
    if git(["status", "--porcelain", "--", name], folder) != "":
        raise ConfigError(f"run protocol {path} has uncommitted changes")


def repo_root(path: Path) -> Path:
    """The git repository holding `path`, whose root a protocol's paths are relative to."""
    top = git(["rev-parse", "--show-toplevel"], path.resolve().parent)
    if top is None:
        raise ConfigError(f"{path} is not in a git repository")
    return Path(top)


def check_registered_run(config: Path, protocol_path: Path, briefs: Sequence[Brief]) -> None:
    """Refuse a held-out run that its committed protocol does not register exactly."""
    require_committed(protocol_path)
    protocol = load_protocol(protocol_path)
    if file_checksum(config) != protocol.story_config_sha256:
        raise ConfigError(
            f"config {config} does not match the checksum registered in {protocol_path}"
        )
    found = sorted(brief.id for brief in briefs)
    if found != sorted(protocol.briefs):
        raise ConfigError(
            f"config briefs {found} differ from the protocol's {sorted(protocol.briefs)}"
        )
    if any(brief.split != protocol.split for brief in briefs):
        raise ConfigError(f"every brief must be in the {protocol.split!r} split")
