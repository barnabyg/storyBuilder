# Qwen 4 thinking controls

On 7 December 2026, KoboldCpp 1.126.1 served the 35B-A3B UD-IQ4_XS
quant at 65,536 tokens. The saved profile used AutoGuess with Jinja off.
Seeing a template under /props alone does not establish that chat uses it.

Enable [KoboldCpp Jinja](https://github.com/LostRuins/koboldcpp.net/blob/main/src/content/docs/docs/reference/flags.mdoc)
with --jinja, keep the embedded template and leave global thinking at default.
Restart and verify before benchmarking. Set reasoning_effort inside
chat_template_kwargs per request. The [Qwen template](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/tokenizer-compat/chat_template.jinja)
accepts off, low, high (default) and xhigh. Avoid conflicting boolean overrides.

## Verification

The ferry story exhausted 8,000 tokens with enable_thinking false. Adding
both off effort fields still started thinking (128-token probe, 82 prompt
tokens). A one-word control looked successful even when the flags had no
observable effect. Use the story for verification.

Sending the embedded template's off rendering directly to /v1/completions
at temperature zero gave 97 prompt tokens and a complete 380-token story.
The rendering sets effort in the system message and closes the empty
thinking block before generation. This isolates formatting as the likely
cause. After enabling Jinja and restarting, chat produced the identical
380-token story with enable_thinking false alone and with both off controls.
High and xhigh produced different output on the same deterministic probe.
An invalid effort also returned HTTP success, so use only documented values.

The uncached xhigh rerun (20261207T085256Z-q4-jinja-101582) used original
review-damage-dev pairs 1, 2, 4, 5, 7, 10, 41 and 56 in both orders.
All 16 decisions passed validation without repair. Qwen 4 selected the intact
story 14/16 times and in both orders on 6/8 pairs. It followed first position
on knowledge leaks 10 and 41 and correctly resolved 56 both ways.
Total latency was 221 s, median 8.6 s and output 18,503 tokens.
The corresponding historical dense xhigh results were 11/16, 5/8,
2,885 s, 126.6 s and 51,990 tokens. This deliberately difficult subset
includes three known dense failures. Keep checking knowledge separately.

## Sampling

The [model card](https://huggingface.co/Qwen/Qwen4-35B-A3B)
suggests temperature 1, top_p 0.95 and presence penalty 0 for thinking,
or 0.7, 0.8 and 1.5 respectively for off. Both use top_k 20, min_p 0
and repetition penalty 1. Test these separately for generation. Hold the
existing deterministic judge settings fixed while isolating template effects.

## Replacement evaluation, 7 December 2026

Use Qwen 4 xhigh in both orders for development screening. Check knowledge
and contradictions independently. Abstain on reversals. Retain independent
review for close preferences, turns and endings. No registered judge changed.

The full runs used the same prompts, seeds, temperature zero and 24,000-token
ceiling as the [historical dense runs](local-llm.md). Context was 65,536
versus 32,768. These timings compare deployed configurations. No paid calls.
The earlier eight pairs overlap the full set. Do not pool them.

| Task and model | Valid / planned | Minutes | Median / p95 seconds | Valid per hour | Input / output tokens | Repairs / truncations |
|---|---:|---:|---:|---:|---:|---:|
| Damage dense | 138/138 | 344 | 89 / 466 | 24 | 831655 / 360542 | 1 / 1 |
| Damage Q4 | 138/138 | 31 | 7 / 43 | 264 | 828076 / 148800 | 1 / 1 |
| Stage 2 dense | 38/40 | 779 | 1045 / 1875 | 2.9 | 321179 / 850980 | 13 / 13 |
| Stage 2 Q4 | 40/40 | 94 | 129 / 316 | 25.5 | 265176 / 517226 | 4 / 4 |
| Blueprint dense | 11/11 | 118 | 599 / 1062 | 5.6 | 73746 / 123453 | 0 / 0 |
| Blueprint Q4 | 11/11 | 32 | 189 / 251 | 20.6 | 73460 / 174606 | 0 / 0 |

Times sum request latency including repairs per order or definition. P95
uses nearest rank. Valid orders include reversals. Across these three jobs,
elapsed inference fell from about 20.7 hours to 2.6 hours.

### Damage

Q4 met both proposed 63/69 thresholds exactly. It picked intact in 132/138
orders, consistently correct on 63 pairs. Dense scored 130/138, 64 correct
pairs and 67 consistent. Q4 chose first 73 times. Its six reversals were
contradictions 34 and 38 and leaks 10, 41, 67 and 68. Dense caught both
contradictions and 67 but missed leaks 19 and 56 that Q4 caught. Knowledge
rose from 5/10 to 6/10. Neither model is reliable there.

### Stage 2

Q4 chose the second position 31/40 times. All 11 reversals favoured second
in both presentations. Only nine pairs produced a stable winner, versus
12 for dense (six reversals and two failed pairs). Against saved Claude
and OpenAI respectively, Q4 matched eight winners each and shared six
inconclusive outcomes each. One stable winner opposed OpenAI, none opposed
Claude. Dense matched eight and seven winners respectively. Shared abstentions
provide no evidence of preference accuracy. These references are model votes.

### Blueprints

On 11 stories, agreement with Claude / OpenAI rose from 68/70% to 85/87%
for scene boundaries and 79/71% to 90/84% for reveals. Scene roles improved
from 66/55% to 73/64%. Main-turn kind changed from 82/91% to 91/64%,
all turns from 83/92% to 80/78%, and ending outcome from 100/100% to
91/91%. Prefer Q4 for provisional segmentation. Review turns and endings.

### Reasoning and repeats

Original damage IDs 1, 2, 4, 5, 7, 10, 19, 21, 41 and 56 cover all seven
types and overweight leaks. Xhigh uses the corresponding full-run rows.

| Effort | Correct both | Consistent | Correct orders | First chosen | Seconds | Median / p95 | Repairs | Input / output | Valid per hour |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | 2 | 2 | 12 | 18 | 58 | 2.7 / 4.0 | 0 | 120380 / 1378 | 1252 |
| Low | 6 | 7 | 15 | 13 | 107 | 5.2 / 7.7 | 1 | 126443 / 6232 | 676 |
| High | 9 | 9 | 19 | 11 | 197 | 9.1 / 16.7 | 0 | 120360 / 15148 | 365 |
| Xhigh | 8 | 8 | 18 | 12 | 271 | 8.8 / 33.3 | 0 | 120380 / 22142 | 266 |

All 20 orders per mode validated. Off used ordinary chat with schema in
the prompt. Reserve it for plumbing. High merits a larger comparison before
changing defaults. Across three fresh xhigh passes, all six order decisions
on 10, 19 and 41 repeated exactly, including two reversals. The Open Window
and The Tell-Tale Heart definitions also matched field for field across
three passes. This tests fixed settings only.

### Additional knowledge checks

Each of 24 synthetic situations has a justified and an unjustified version,
classified independently in shuffled order. Q4 caught 24/24 leaks and
accepted 23/24 controls after allowing fenced JSON. The disputed control
implies a witness saw a hiding place through a fence. Q4 wanted explicit
confirmation. These short, targeted questions are much easier than detecting
a leak inside a whole story. Their labels are author expectations.

Local evidence is under runs/q4eval, runs/*-q4eval-* and
runs/blueprints/format/draft2-q4*. These ignored files are machine-local.

### Story generation and review

The [ten briefs](evidence/qwen4-2026-12-07/briefs.txt) use the same
instruction, “Write a finished short story of 400 to 550 words in English.
Return only the story.” Both additional tasks use temperature zero, seed
2400, xhigh and a 24,000-token cap. Each [knowledge case](evidence/qwen4-2026-12-07/cases.txt)
contains the setup, control, leak and ending separated by vertical bars.
See also the [full blueprint comparison](evidence/qwen4-2026-12-07/agreement.md).

Q4 completed all ten stories within the word range (469–537 by whitespace).
It took 552 s, median 48.5 s, p95 113.9 s, 659 input and 53,622 output
tokens, or 65 completed stories/hour. The 48 knowledge calls took 120 s,
median 1.9 s, p95 5.7 s, 4,228 input and 11,426 output tokens, or 1,441
completed calls/hour. Neither task had truncations or retries. Completion
and length do not establish prose quality. The matched dense run used identical request fields apart from model ID.
It caught all 24 leaks and accepted 22/24 controls. One disputed control
announces a jury result without specifying whether the exact count was
announced. The other explicitly rules out one of two exits. Treat the
one-point difference as inconclusive. Dense took 734 s (median 12.4 s,
p95 33.2 s, 5,666 input and 16,459 output tokens, 235 calls/hour).

Dense finished eight stories, all within range. Briefs 1 and 10 exhausted
the cap. Including failures, dense took 5,494 s (median 428 s, p95 1,237 s,
959 input and 107,359 output tokens, 5.2 completed stories/hour). Separate
larger-cap retries also ended by length at 26,215 tokens and are excluded.
The eight surviving pairs have identical request settings and anonymous
A/B readings under runs/q4eval. The original ten assignments balanced
first position. The owner waived blind review. Prose preference remains unknown. Score completion separately
from preference among survivors. Qwen 4 is the adopted local development default
for throughput. Keep close comparisons and prose quality under review.
