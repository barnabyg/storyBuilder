# Local Qwen on KoboldCpp

Calibration on 3 December 2026 for [issue 122](https://github.com/barnabyg/storyBuilder/issues/122).
All story results are **judged by AI**. Agreement measures reproducibility across
models. It cannot establish which reading a human would prefer.

| Job | Use this setup? | Reason |
| --- | --- | --- |
| Smoke tests | Yes | Free live calls exercise prose, schema validation and repair. |
| First-pass coherence judging | No | Reversing story order changed most decisions. |
| Bulk blueprint encoding | No | Scene boundaries, roles and main turns diverged too often for structure matching. |

The judging calibration failed, so the proposed general agent permission and
brief-matching follow-up remain deferred. No paid calls were made.

## Run a smoke test

Start KoboldCpp with Qwen3.8-27B Q4_K_M, a 32,768-token context and the
OpenAI-compatible endpoint on port 5001. This run used KoboldCpp 1.122 with
Jinja enabled. Check `http://localhost:5001/v1/models` for the loaded ID
`koboldcpp/Qwen3.8-27B-Q4_K_M`. If it changes, update both the model and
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
uv run nde run configs/local/damage.yaml
uv run nde run configs/local/stage2.yaml
$judge = 'local/koboldcpp/Qwen3.8-27B-Q4_K_M'
$reports = New-Item -ItemType Directory -Path "runs/local-$([guid]::NewGuid())"
Copy-Item batches/review-damage-dev $reports.FullName -Recurse
uv run nde review damage-report review-damage-dev --batches-dir $reports.FullName --judge $judge
uv run nde blueprints draft-define configs/local/draft2.yaml
uv run nde blueprints agree --set Qwen configs/local/draft2.yaml --set Claude configs/blueprints/format/draft2-claude.yaml --set OpenAI configs/blueprints/format/draft2-openai.yaml --pair Claude OpenAI --pair Qwen Claude --pair Qwen OpenAI --out runs/local-agreement.md
```

For the thesis comparison, use the latest batch records under the
[review rules](review.md) for each judge, pair and order. Compare the two
order-normalised preferences per judge, then count matching pair outcomes,
opposite winners and cases where only one judge tied. Saved definitions are
reused on rerun. Use a fresh output directory when changing the encoder.
