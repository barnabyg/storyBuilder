# Narrative Diffusion Engine

Research tooling for structured story planning. See
[the proposal](Narrative_Diffusion_Writing_Engine_Proposal.md) and
[the implementation plan](docs/IMPLEMENTATION_PLAN.md).

Inspect saved narrative plans with the [plan workflow](docs/narrative-plans.md).
Replay [planned scene state](docs/state-ledger.md) before writing prose.
Generate a reproducible [G-schema evidence packet](docs/schema-evidence.md) from saved inputs.
Compare [development tiers and freeze an owner selection](docs/tier-selection.md).
Generate [validated C plans](docs/generated-plans.md) and write them through
the [shared prose pipeline](docs/baseline-c.md). Inspect
[equal-budget comparisons](docs/bc-comparisons.md) and
[final-prose realisation evidence](docs/realisation.md).
Require [strict gate readiness](docs/gate-readiness.md) before blind admission,
then produce a [protocol-bound G1 decision](docs/g1-decision.md) after closure.
[G1 and its one retest did not pass](docs/g1-four-pairs.md) on 30 October 2026, so the
diffusion track has stopped: the schema, benchmark, harness and planner are the result.
Phase 5–7 tooling, tested on fixtures only, was archived on 30 November 2026 (see below).
A separate exploratory attempt to fix the defects the owner found while reading writes
[continuity stories](docs/continuity.md) from character sheets and a scene clock. After
reading one on 31 October 2026, the owner decided it works and needs no further proof runs.
The [Story Builder GUI](docs/gui.md) writes and shows them in a local web page: double-click
`run.bat` to start it. [Layered stories](docs/layered.md) add the proposal's narrative
layers to the continuity plan, as the first stage of the
[plan for the original intent](docs/original-intent-plan.md). The
[AI reviewer](docs/review.md) judges stories in place of the owner, once it passes a
planted-damage check.

## Setup

Install [uv](https://docs.astral.sh/uv/) 0.8.14 (pinned by `required-version` in
`pyproject.toml`), then:

```powershell
uv sync
```

`uv sync` creates `.venv` with the runtime and development dependencies.

```powershell
uv run nde --version
```

## Running experiments

```powershell
Copy-Item .env.example .env   # then add your API key
uv run nde run configs/smoke.yaml
```

See [docs/experiments.md](docs/experiments.md) for configs, prompt templates and
run directories.
The G0 model benchmark is described in [docs/benchmark.md](docs/benchmark.md).
Benchmark briefs (format, drafting, freezing) are described in
[docs/briefs.md](docs/briefs.md), and the rubric in [docs/rubric.md](docs/rubric.md).
Blind evaluation (batches, the reader and reports) is described in
[docs/evaluation.md](docs/evaluation.md), and the Phase 1 instrument check in
[docs/instrument-check.md](docs/instrument-check.md). A one-day trial of Claude models as
judge and writer is in [docs/claude-trial.md](docs/claude-trial.md).

## Archived diffusion and corpus code

The Phase 5 corpus extraction, Phase 6 reconstruction and Phase 7 conditional planning
(Candidate E) code was archived on 30 November 2026, after the reopened thesis test
did not pass ([Stage 2](docs/stage2.md)) and under the owner's decision D7. It had run
only on tiny test fixtures. Restore it from the git tag
[`archive/diffusion-corpus-2026-11-30`](https://github.com/barnabyg/storyBuilder/tree/archive/diffusion-corpus-2026-11-30),
which also holds its documentation. The corpus provenance, records and exemplar-reading
modules stay, because the calibration stories, G-schema evidence and the C and D
planners use them.

Stage 2 tested structure the AI invented by itself, not structure taken from successful
stories. The owner's [pattern pilot](docs/patterns.md) then wrote stories to a rulebook
drawn from 25 well-regarded stories: judged by AI, they won 7 of 10 pairs against
current Story Builder, with no losses. A full test on held-out briefs waits for the
owner's decision. [Blueprints](docs/blueprints.md) followed: a coded record of one
story's structure, decoded into new stories, and a
[study of the blueprint format](docs/blueprint-format.md).
The [500-story study specification](docs/blueprint-study-v1.md) freezes Draft 2
for the discovery pilot and includes a worked example.
The [50-story reliability review](docs/discovery-reliability.md) explains which
measurements can support comparisons and how to replay the evidence.
The [Draft 3 trial](docs/discovery-draft3.md) revisits those same 50 stories
with separate inference and confirmation citations.
The [brief construction pilot](docs/brief-construction.md) starts with genre,
theme and setting and optionally uses a saved structure to invent the brief.
Three [brief evaluations](docs/brief-construction.md#evaluating-the-same-draws)
separately test reader preference, structural fit and resemblance to the source.
The [72-brief comparison](docs/brief-development-findings.md) found that
blueprints influenced endings but showed no clear gain in appeal. The owner
ended this experiment on 7 December 2026. Story Builder's defaults are unchanged.

## Verification

One canonical, non-mutating command runs every gate in order:

```powershell
uv run nde-verify
```

| # | Gate | Tool |
| --- | --- | --- |
| 1 | Formatting check | `ruff format --check` |
| 2 | Lint and style | `ruff check` (the full rule selection in `pyproject.toml`) |
| 3 | Type checking | `pyright` in strict mode, warnings as errors |
| 4 | Static bug analysis | `ruff check --select B,S` (flake8-bugbear and bandit rules) |
| 5 | Automated tests | `pytest`, with warnings as errors; `live` tests excluded |
| 6 | Dependencies and secrets | `detect-secrets`, `uv lock --check`, `pip-audit` over every locked group |
| 7 | Build | `uv build` into a temporary directory |

A gate fails on a non-zero exit **or** on any warning in its output. Later
gates still run after a failure, so one run shows every problem. The command
exits non-zero if any gate failed.

Gate 4 has no separate analyser: ruff's bugbear and bandit rule sets cover
static bug and security analysis for this codebase. Every inline suppression
names what it suppresses (`# noqa: <rule>`, or `# pragma: allowlist secret` for
a secret-scan false positive) and has its justification beside it.
The only broader exceptions are the per-file ignores for `tests/**` in
`pyproject.toml` (assert statements and literal expected values), justified
there, and the secret-scan exclusions for exact checksum and identity files
and the [frozen pilot design](examples/brief-pilot/design.json), which contains
a public Git commit hash. Each exclusion has a justification in
`_SECRET_SCAN_EXCLUDES` in `src/nde/verify/steps.py`.
The code has no type-checker suppressions.

CI (`.github/workflows/verify.yml`) runs the same command headless on every
push and pull request. Before pushing, `uv run nde-verify --quick` runs every gate
except the tests in under a minute; see [docs/verification.md](docs/verification.md).

Run locally, `nde-verify` also serves a live dashboard on localhost and prints
its address as `TEST_DASHBOARD_URL=...`. Turn it off with `--no-dashboard` or
`NDE_DASHBOARD=0`; it never runs in CI. See
[docs/verification.md](docs/verification.md).

Line endings are fixed to LF by `.gitattributes`, overriding
`core.autocrlf` on Windows checkouts.

### Live tests

Tests that call a real LLM provider are marked `live` and are excluded by
default. Run them explicitly:

```powershell
uv run pytest -m live
```
