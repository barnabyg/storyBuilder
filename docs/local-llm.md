# Local Qwen on KoboldCpp

For unattended encoding, see [resumable blueprint batches](blueprint-batches.md).

Use **Qwen 4 35B-A3B UD-IQ4_XS** for new local development. Enable Jinja,
leave global thinking at default and use 65,536 tokens. Run the
[smoke test](#run-a-smoke-test) first. For coherence use the xhigh configs
in `configs/local`, compare both orders and abstain on reversals. Check
knowledge separately. Reserve thinking off for plumbing. Review turns and
endings independently. See the [replacement evaluation](qwen4-local.md).
Owner prose review was waived. Registered runs retain their original models.

For historical Qwen 3.8 replay load the dense Q4_K_M profile with Jinja and
32,768 tokens. Use `configs/local-dense` for the December 3 comparisons below.
For brief construction and review, set the following in a separate PowerShell
session before resuming dense work. Close that session when finished.

```powershell
$env:NDE_BRIEF_MODEL = 'koboldcpp/Qwen3.8-27B-Q4_K_M'
```

Keep existing study directories with their original model. Choose fresh
output directories for new studies. Qwen 4 blueprint configs already use
separate directories. The override applies only to the brief client.

## Thinking-disabled baseline

Calibration on 3 December 2026 for [issue 122](https://github.com/barnabyg/storyBuilder/issues/122).
All story results are **judged by AI**. Agreement measures reproducibility across
models. It cannot establish which reading a human would prefer.

| Job | Use this setup? | Reason |
| --- | --- | --- |
| Smoke tests | Yes | Free live calls exercise prose, schema validation and repair. |
| First-pass coherence judging | No | Reversing story order changed most decisions. |
| Bulk blueprint encoding | No | Scene boundaries, roles and main turns diverged too often for structure matching. |

The original judging calibration failed, so #122 deferred general agent permission
and brief matching. No paid calls were made.

## Run a smoke test

Start KoboldCpp with Qwen 4 35B-A3B UD-IQ4_XS, Jinja enabled, a 65,536-token context and the
OpenAI-compatible endpoint on port 5001. The Qwen 4 evaluation used KoboldCpp 1.126.1. Check `http://localhost:5001/v1/models` for the loaded ID
`koboldcpp/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002`. If it changes, update both the model and
its price key in the relevant [local config](../configs/local/).

From the repository root, with the project's pinned uv on PATH, run

```powershell
uv run nde run configs/local/koboldcpp.yaml --no-cache
```

Expect a successful run and a lighthouse opening line in the new run's
`outputs.jsonl`. The configs use the existing chat client, no key, zero input
and output prices and a 900 s timeout. Set `NDE_LOCAL_BASE_URL` to override
`http://localhost:5001/v1` (the calibration used the equivalent IPv4 loopback
address). Keep this pointed at a free local server. Registered runs retain
their specified models and rules.

## Connection checks

- Two live smoke calls at temperature 0 and seed 2400 returned identical
  31-token prose. This checks one prompt on this setup.
- Asked for a greeting twice, with only the JSON schema requiring a field
  `unexpected` equal to `blue`. Both replies matched exactly. Schema mode
  stays on. The application still validates replies and allows two repairs.
- The configs request `enable_thinking: false` in `chat_template_kwargs`.
  Neither smoke reply nor any of the 190 calibration replies contained
  a thinking block. No client stripping was needed.
- Counted both message bodies separately with `/api/extra/tokencount`.
  A two-message control measured 16 additional chat tokens (20 versus 4).
  The largest draft-2 prompt across the 25 pattern stories, *The Lady with
  the Dog*, measured 10,107 before wrapping. Chat usage reported exactly
  10,123 prompt tokens when sent with a four-token reply limit. This checks
  the current corpus. The longest judge call also matched (6,117 + 16 = 6,133). Leave room for replies and repairs on longer inputs.
- Mean uncached latency was 9.4 s per judge call (178 calls, 12,266 output
  tokens in 1,669 s) and 92.7 s per blueprint including repair (11 stories,
  17,574 output tokens in 1,020 s). That is 7.4 and 17.2 output tokens/s
  respectively including prompt processing and any queue time. Sample
  server decode speeds were 32.3 tokens/s for a judge call and 15.3 for
  *The Tell-Tale Heart*. No judge call needed repair.

## Planted damage · judged by AI

**Failed both 90% thresholds.** On `review-damage-dev`, Qwen selected the
intact story in both orders on 26/69 (38%) and selected the same story in
both orders on 30/69 (43%). It chose the first story presented on 108/138
calls. Four consistent mistakes were all contradictions. The
[paid judges](claude-trial.md) detected damage on 67/69 (Claude) and
68/69 (OpenAI).

| Damage | Intact in both orders | Consistent in both orders |
| --- | ---: | ---: |
| Contradiction | 1/10 | 5/10 |
| Flowery prose | 9/9 | 9/9 |
| Impossible timing | 2/10 | 2/10 |
| Knowledge leak | 0/10 | 0/10 |
| Scene order | 4/10 | 4/10 |
| Unintroduced character | 4/10 | 4/10 |
| Unmotivated turn | 6/10 | 6/10 |

Both judging runs used `judge_coherence` v1, seed 2400, one Qwen judge,
both presentation orders and the usual scoring rules. Run IDs were
`20261203T112649Z-koboldcpp-damage-fd0574` and
`20261203T114804Z-koboldcpp-stage2-c5e9f2`.

## Thesis pairs · judged by AI

On the same 20 cached pairs in `stage2-layered-20261130`, Qwen preferred
continuity on 4, layered on 6 and tied on 10. A winner must win both orders.
The comparison uses each paid judge's saved verdicts. The
[registered result](stage2.md) stands.

| Compared with Qwen | Same winner | Both tied | Total agree | Only one tied | Opposite winners |
| --- | ---: | ---: | ---: | ---: | ---: |
| OpenAI gpt-6.2-sol | 7 | 3 | 10/20 | 10 | 0 |
| Anthropic claude-fable-5-2 | 6 | 3 | 9/20 | 11 | 0 |

Zero opposite winners gives little reassurance here. Qwen tied on seven
pairs where each respective paid judge picked a winner.

## Draft 2 · judged by AI

All 11 [format-study](blueprint-format.md) stories encoded at seed 2600.
Only *Miss Brill* needed repair (one retry). Qwen agreed with both references
on whether the question was answered and on the outcome. Its scene splits
were less reliable. For *Miss Brill* it found 18 scenes against two from each
reference. For *Hands* it found 25 against six and eight. These differences
matter when choosing a structure for a new brief.

The first column of scores reproduces the paid comparison. Each cell averages
the same 11 stories using `nde blueprints agree`, with position tolerances of
0.05 for scene breaks and 0.10 elsewhere. Reveals and details are matched in
both directions. This small development set has no formal encoder pass rule.

| Field | Claude / OpenAI (11) | Qwen / Claude (11) | Qwen / OpenAI (11) |
| --- | --- | --- | --- |
| scene breaks | 86% | 65% | 61% |
| scene roles (six) | 71% | 47% | 53% |
| climax | 91% | 73% | 82% |
| main turn | 73% | 45% | 55% |
| ending code | 73% | 64% | 91% |
| key reveals | 83% | 77% | 63% |
| details | 57% | 47% | 31% |
| viewpoint | 73% | 91% | 64% |
| protagonist changes | 82% | 64% | 82% |
| ending: answered | 100% | 100% | 100% |
| ending: outcome | 100% | 100% | 100% |
| ending: late reveal | 91% | 82% | 91% |
| ending: realisation | 73% | 82% | 91% |
| ending: self caused | 100% | 91% | 91% |
| ending: defeats intent | 100% | 91% | 91% |
| question kind | 64% | 55% | 55% |
| opposition | 82% | 55% | 64% |
| question answered at | 82% | 91% | 91% |
| main turn kind | 73% | 45% | 55% |
| twist | 91% | 73% | 73% |
| all turns | 89% | 83% | 85% |

## Repeat the comparisons

The smoke test works without the study data. Calibration needs the two
existing local batches (including sealed keys and paid verdicts), the raw
pattern corpus and both saved draft-2 encoding directories. These are ignored
local data. The commands below make only local inference calls. They add judge
records to the batches, so select judges explicitly for later reports. Use a
copy for the damage report to preserve any earlier report.

```powershell
uv run nde run configs/local-dense/damage.yaml
uv run nde run configs/local-dense/stage2.yaml
$judge = 'local/koboldcpp/Qwen3.8-27B-Q4_K_M'
$reports = New-Item -ItemType Directory -Path "runs/local-$([guid]::NewGuid())"
Copy-Item batches/review-damage-dev $reports.FullName -Recurse
uv run nde review damage-report review-damage-dev --batches-dir $reports.FullName --judge $judge
uv run nde blueprints draft-define configs/local-dense/draft2.yaml
uv run nde blueprints agree --set Qwen configs/local-dense/draft2.yaml --set Claude configs/blueprints/format/draft2-claude.yaml --set OpenAI configs/blueprints/format/draft2-openai.yaml --pair Claude OpenAI --pair Qwen Claude --pair Qwen OpenAI --out runs/local-agreement.md
```

For the thesis comparison, use the latest batch records under the
[review rules](review.md) for each judge, pair and order. Compare the two
order-normalised preferences per judge, then count matching pair outcomes,
opposite winners and cases where only one judge tied. Saved definitions are
reused on rerun. Use a fresh output directory when changing the encoder.

## Xhigh follow-up

All results below are **judged by AI**.

[Issue 125](https://github.com/barnabyg/storyBuilder/issues/125) uses the same
model, corpus and prompts as the thinking-disabled baseline above. This is
development calibration. The registered Stage 2 result stands.

### Replay xhigh

Use the historical dense setup above for this replay.
From the repository root, run each job once. Keep the endpoint spelling,
config, model and cache fixed when resuming. Each completed reply is cached,
including repair attempts. Repeat the interrupted command to reuse them.
Draft definitions also persist per story. Use a fresh provider name and
definition directory if changing the setup.

```powershell
$env:NDE_LOCAL_BASE_URL = 'http://127.0.0.1:5001/v1'
uv run nde run configs/local-dense/damage-xhigh.yaml
uv run nde run configs/local-dense/stage2-xhigh.yaml
uv run nde blueprints draft-define configs/local-dense/draft2-xhigh.yaml

$judge = 'local-xhigh/koboldcpp/Qwen3.8-27B-Q4_K_M'
$reports = New-Item -ItemType Directory -Path "runs/xhigh-$([guid]::NewGuid())"
Copy-Item batches/review-damage-dev $reports.FullName -Recurse
uv run nde review damage-report review-damage-dev --batches-dir $reports.FullName --judge $judge
uv run nde blueprints agree --set Xhigh configs/local-dense/draft2-xhigh.yaml --set Off configs/local-dense/draft2.yaml --set Claude configs/blueprints/format/draft2-claude.yaml --set OpenAI configs/blueprints/format/draft2-openai.yaml --pair Claude OpenAI --pair Off Claude --pair Off OpenAI --pair Xhigh Claude --pair Xhigh OpenAI --out runs/xhigh-agreement.md
```

Only the local model runs. The comparison reads saved definitions, including
the thinking-disabled ones. Both token prices are zero and unpriced models
remain disabled. The distinct provider name separates verdicts and cache keys.
Select judges explicitly when reading the batches.

The opt-in provider API `kobold-thinking` uses chat completions and KoboldCpp's
context and token-count endpoints. Native schema mode suppressed thinking in
the pilot, so these configs put the schema in the prompt. They request
`reasoning_effort: xhigh` both at top level and alongside
`enable_thinking: true` in `chat_template_kwargs`. Temperature is zero.
Seeds are 2400 for judging and 2600 for draft 2. Each attempt allows up to
24,000 generated tokens including reasoning. The client recounts each message
and reserves 32 extra tokens per message for this template, reducing the cap
to fit. Check that allowance again if changing templates.

A live probe returned nonempty `reasoning_content`. Every accepted reply must
stop normally and contain nonempty separate reasoning or a complete leading
`<think>` block. Only the final text enters validation and the cache. Missing
thinking, unfinished replies and malformed answers can trigger up to two
repairs. Transport timeouts (7,200 s) use the existing bounded retry policy.

### Damage qualification

**Passed both thresholds** in the standard damage report for
`20261203T134407Z-koboldcpp-xhigh-damage-f1670c`. Each threshold required
63/69. Use xhigh in both orders for first-pass coherence screening.
Check who could know what separately,
even when the judge agrees with itself. Confirm consequential decisions
independently. Keep thinking off for quick plumbing checks.

| Damage | Off intact / consistent (counts) | Xhigh intact / consistent (counts) | Pairs |
| --- | ---: | ---: | ---: |
| Contradiction | 1 / 5 | 10 / 10 | 10 |
| Flowery prose | 9 / 9 | 9 / 9 | 9 |
| Impossible timing | 2 / 2 | 10 / 10 | 10 |
| Knowledge leak | 0 / 0 | 5 / 8 | 10 |
| Scene order | 4 / 4 | 10 / 10 | 10 |
| Unintroduced character | 4 / 4 | 10 / 10 | 10 |
| Unmotivated turn | 6 / 6 | 10 / 10 | 10 |
| **All** | **26 / 30** | **64 / 67** | **69** |

Intact means the intact story won in both orders. Consistency also counts
the same wrong winner twice. Xhigh flipped on pairs 10 and 19 and consistently
preferred the leak on 41, 56 and 68. All 138 orders produced valid decisions.
Pair 11 BA reached the output ceiling and succeeded on its one repair.

| Sample | Intact both | Consistent | Correct orders | First position chosen |
| --- | ---: | ---: | ---: | ---: |
| Off, all | 26/69 | 30/69 | 91/138 | 108/138 |
| Xhigh, all | 64/69 | 67/69 | 130/138 | 69/138 |
| Off, outside pilot | 25/62 | 28/62 | 84/124 | 96/124 |
| Xhigh, outside pilot | 58/62 | 61/62 | 117/124 | 63/124 |

Exclude one-based pairs 1, 2, 4, 5, 7, 10 and 21 to reproduce the last two
rows. They were the first example of each damage type. The full run repeated
them and reproduced the pilot's 6/7 xhigh intact wins. Off here always means
the native-schema #122 baseline. The exploratory prompt-schema off control
also won 1/7. Schema delivery changed alongside thinking in the full comparison.

### Stage 2 comparisons

**Use xhigh as an additional development judge.** Confirm consequential
comparisons independently. Counting shared ties, agreement rose from 9/20
to 11/20 with Claude and fell from 10/20 to 9/20 with OpenAI. This comparison
reuses the same 20 saved story pairs and the latest saved verdict for each
paid judge, pair and order. No stories were generated. Run
`20261203T192818Z-koboldcpp-xhigh-stage2-46abe9` preferred continuity six
times and layered six times. It chose the first position on 19/38 valid orders.

| Local setting and saved reference | Same winner | Shared tie | Only local tied | Only reference tied | Opposite winners |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off / OpenAI | 7 | 3 | 7 | 3 | 0 |
| Xhigh / OpenAI | 7 | 2 | 6 | 4 | 1 |
| Off / Claude | 6 | 3 | 7 | 4 | 0 |
| Xhigh / Claude | 8 | 3 | 5 | 4 | 0 |

Under the review rules a winner needs both orders. Six xhigh ties were
reversals. Two more were failures (4 BA and 13 AB exhausted repairs).
Both paid judges picked winners on those two pairs. To count failures
separately, subtract two from each xhigh “only local tied” cell. Of 53
attempts, 13 hit the length limit and two more stopped without an acceptable
answer. Eleven orders needed repair, nine recovered. The registered comparison
and its judges are unchanged.

### Draft 2 with thinking

**Use xhigh for provisional main turns and ending summaries. Avoid unattended
bulk encoding for scene-level matching.** All 11 stories validated on the
first attempt, without truncation. Main-turn position and kind now meet or
exceed paid-to-paid agreement on this small sample. Scene breaks still trail
by 16–18 percentage points. Roles improved more against Claude than OpenAI,
and climax agreement fell against both. Check the selected structure before
using it. [Issue 126](https://github.com/barnabyg/storyBuilder/issues/126)
asks whether matching a core to a brief helps.

The same tolerances and 11 stories apply to every column.

| Field | Claude / OpenAI (11) | Off / Claude (11) | Off / OpenAI (11) | Xhigh / Claude (11) | Xhigh / OpenAI (11) |
| --- | --- | --- | --- | --- | --- |
| scene breaks | 86% | 65% | 61% | 68% | 70% |
| scene roles (six) | 71% | 47% | 53% | 66% | 55% |
| climax | 91% | 73% | 82% | 64% | 73% |
| main turn | 73% | 45% | 55% | 73% | 82% |
| ending code | 73% | 64% | 91% | 73% | 82% |
| key reveals | 83% | 77% | 63% | 79% | 71% |
| details | 57% | 47% | 31% | 57% | 50% |
| viewpoint | 73% | 91% | 64% | 82% | 73% |
| protagonist changes | 82% | 64% | 82% | 73% | 91% |
| ending: answered | 100% | 100% | 100% | 100% | 100% |
| ending: outcome | 100% | 100% | 100% | 100% | 100% |
| ending: late_reveal | 91% | 82% | 91% | 82% | 91% |
| ending: realisation | 73% | 82% | 91% | 91% | 82% |
| ending: self_caused | 100% | 91% | 91% | 91% | 91% |
| ending: defeats_intent | 100% | 91% | 91% | 82% | 82% |
| question kind | 64% | 55% | 55% | 55% | 73% |
| opposition | 82% | 55% | 64% | 73% | 64% |
| question answered at | 82% | 91% | 91% | 73% | 64% |
| main turn kind | 73% | 45% | 55% | 82% | 91% |
| twist | 91% | 73% | 73% | 73% | 82% |
| all turns | 89% | 83% | 85% | 83% | 92% |

### Time cost

Each unit is one presentation order or one story. Sum attempt latencies per
unit in `calls.jsonl`, including repairs and failures, then take the mean and
median. Rates divide units and reported completion tokens by total elapsed
call time. Tokens include thinking. Truncations count cached responses with
`finish_reason: length`. No transport retries were needed.

| Job | Mean s | Median s | Units/h | Tokens/s | Attempts | Repairs | Truncations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Damage off | 9.2 | 9.3 | 391 | 7.3 | 138 | 0 | 0 |
| Damage xhigh | 149.6 | 88.9 | 24.1 | 17.5 | 139 | 1 | 1 |
| Stage 2 off | 9.9 | 9.9 | 363 | 7.5 | 40 | 0 | 0 |
| Stage 2 xhigh | 1167.9 | 1044.7 | 3.1 | 18.2 | 53 | 13 | 13 |
| Draft 2 off | 92.7 | 73.1 | 38.8 | 17.2 | 12 | 1 | 0 |
| Draft 2 xhigh | 643.6 | 598.6 | 5.6 | 17.4 | 11 | 0 | 0 |

On this machine the three xhigh jobs consumed 20.7 hours of local inference
on 3–4 December 2026, with zero provider spend. Allow about five minutes for
both orders of a damage pair on average, versus 39 minutes for a Stage 2 pair.
