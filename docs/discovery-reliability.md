# What can we measure from 50 story blueprints?

[Issue 150](https://github.com/barnabyg/storyBuilder/issues/150) · December 2026 ·
Automated review with one owner design decision. No human accuracy score.

**Decision.** Continue collecting stories. Revise before encoding the remaining
450 for the intended rulebook. Draft 2 can support a
map of where important events tend to fall. For a rulebook about exact scene
sequences, numbers of turns or how plants pay off, revise the measurements
and repeat the affected pilot checks first. Keep the original readings.

## Scope of issue 150

The 50-story pilot and its independent repeats used local Qwen 4 xhigh.
The Claude and OpenAI comparisons below reuse saved readings. The
[Draft 3 rerun](discovery-draft3.md) also used local Qwen and kept the
decision to defer wider encoding.

The later [paid model comparison](evidence/discovery-models.md) had separate
authorisation. It explored model choice for a future experiment. Its costs,
partial repeats and recommendations are outside issue 150 and do not
contribute to the pilot metrics or authorise further inference.

## What worked

Local Qwen 4 xhigh saved all 50 stories by 15 authors in 2 h 36 min of
active attempts. Four needed one repair each. There were no failed attempts
or completed call retries. At 19.3 stories per hour, another 450 comparable
stories would take about 23 hours before any repeats. No paid inference ran.

The [evidence tables](evidence/discovery-150.md) separate two questions.
Does the same encoder repeat its reading with a different seed? Do other
encoders read the same text similarly? Both comparisons use the same 11
previously studied stories by seven authors. This is a convenience sample.
The saved Claude and OpenAI readings are independent interpretations, not
human answers. A single categorical disagreement moves a score by nine
percentage points. No validation authors were used.

**All 11 fresh Qwen readings exactly reproduced the original definitions**,
including the prose explanations. The call records show seed 2610 and no
cache hits. The repeats took 32 minutes with no repairs or failures. At
temperature zero a seed change may have little effect. This establishes
repeatability on this setup only. It gives no independent vote for a reading.

## What to use

These are judgement calls for exploratory analysis. No pass threshold was
registered. Percentages below compare the pilot with Claude and OpenAI,
respectively. Agreement on position can hide disagreement about meaning.

| Status | Measurement | Interpretation |
| --- | --- | --- |
| Reliable for this input | Source identity, paragraph order, cleaned word counts and positions derived from a specified citation | Reproducible for the pinned edition and extraction. The choice of citation remains a judgement. |
| Approximate, strongest candidates | Scene boundary locations and protagonist outcome | Exact boundary coverage averages 79% and 83%. Outcome agrees on 10 of 11 with each reader. Preserve mixed and unclear. Check who the protagonist is and what they wanted. |
| Approximate | Scene count, length, function and resolution share | Exact counts match on only 3 and 4 stories. In *Araby* the three counts are 14, 8 and 15. A shared boundary can survive several extra splits. Avoid exact role sequences. |
| Approximate | Main turn, climax, selected turns and key reveal locations | Exact climax paragraphs agree on 5 of 11 with each reader. Exact reveal coverage is 60% and 57%. Use broad bands and inspect the events before interpreting them. |
| Approximate | Answer timing for answered questions, opposition, turn kind, viewpoint, change, late reveal, realisation, self-causation and defeated intent | Report components separately. Compare alternatives and leave unresolved cases unknown. Never interpret the final placeholder of an open question as an answer. |
| Exclude from primary analysis | Exact twist timing, composite ending code, question kind and onset, question duration, plant-to-payoff rules | Readers disagree about what is being asked, when a reader learns something and which details matter. Paired detail timing agrees only 59% with either reader. |
| Exclude until checked | Tension, character entries and roles, learner identity, withheld status, turn size and direction, exact inciting event | Insufficient independent evidence. An inciting scene start is only a proxy. |
| Exclude as natural frequencies | Counts of turns, reveals and payoffs, mandatory main-turn presence and separation of twist from main turn | The instructions select important events, suggest a reveal count and constrain the answers. Qwen fills all four turn slots in 49 stories and all four payoff slots in 48. |

The usual tolerance lets a reveal move by a tenth of a story. Even pairing
**different** stories by different authors gives 64% and 54% reveal agreement,
compared with 90% and 84% on the same stories. For scene breaks the corresponding
figures are 35% and 38% versus 85% and 87%. The different-story check illustrates
how much the scoring rule can match by timing alone. It is not a significance test.

Fourteen selected plants in ten stories start beyond halfway despite the prompt.
Exclude those pairs pending review. The twist paragraph in *The Open Window*
starts at 79%, close enough to the last-fifth boundary to require reading it.
The raw agreement tables preserve the historical scoring rules for comparison.
Use the conditional rows for answer and twist timing. Retain all flagged
definitions unchanged and record corrections separately.

## Owner review

The owner wants separate locations for the first reasonable inference and
confirmation. The [review record](discovery-owner-review.md) preserves the
decision and optional source comparisons. No personal reading or approval of
an individual annotation was supplied.

For the next trial, add the two citations in a new experimental version,
distinguish scene changes from summary or recollection, and check plant
positions against the source. If counts matter, remove the four-item limits
and measure whether independent readings still select the same events.
Repeat affected checks on discovery material before scaling. Keep old
formats readable and do not fold revised results into this baseline.

## Focused verification

From the repository root in PowerShell 7 with uv 0.8.14, run the offline
tests for blueprint formats, batch recovery, discovery, replay and verification.
They use fixtures and require neither model access nor archived runs.

```powershell
uv run --locked pytest -q tests/test_blueprint_bulk.py tests/test_blueprint_draft.py tests/test_blueprint_study_spec.py tests/test_blueprint_v3.py tests/test_blueprints.py tests/test_discovery_report.py tests/test_discovery_screen.py tests/test_discovery.py tests/test_patterns.py tests/test_verify.py
```

The pilot branch passed all 98 tests. The saved-input checks below reproduced
the committed baseline and [Draft 3 evidence](evidence/discovery-draft3.md).
See the [local screen](evidence/discovery-screen.md) for the separate payoff
experiment and its expected totals.

## Replay

From the repository root in PowerShell 7 with the pinned uv, the
[prepared sources](discovery-corpus.md), both saved local batches and historical
Draft 2 Claude and OpenAI directories under `runs/blueprints/format`, run

```powershell
uv run --locked python -m nde.blueprints.discovery_report
```

Expect `runs/blueprints/discovery/evidence.md` with 50 pilot entries and
11 comparisons per pair. The command reads local evidence only. A clean
clone includes the published tables. Raw runs are ignored and must be
restored for replay. Missing readings or mismatched texts stop the report.

To reproduce the **local** inputs separately, start Qwen as described in
the [local guide](local-llm.md). From the same directory run

```powershell
uv run nde patterns prepare-discovery && uv run nde blueprints draft-define configs/local/discovery.yaml --batch-seconds 172800 && uv run nde blueprints draft-define configs/local/discovery-repeat.yaml --batch-seconds 43200
```

Batch mode verifies and skips saved results. Use a fresh checkout with the
sources available for fresh inference. Seed 2600 and seed 2610 use the same
temperature-zero prompt and separate directories. The comparison manifest
uses the historical mirror URL. The report checks the extracted text itself.
Do not rerun paid encoders. See the [measurement specification](blueprint-study-v1.md)
for matching, missingness and limitations.
