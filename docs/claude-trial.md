# Claude credit trial

**Status:** run on 2 December 2026, with Anthropic credit that expired on 3 December. The
owner approved up to US$90. All results are judged by AI; no person read the stories.

The project's reviews had all come from one OpenAI judge, `gpt-6.2-sol`, of the same
family as the writer, `gpt-6.1-sol`. This trial added Claude as a second, independent
judge and tried it as the writer.

## Setup

- **Provider.** A provider with `api: anthropic` calls Anthropic's Messages API through
  the official `anthropic` SDK ([`anthropic_client.py`](../src/nde/llm/anthropic_client.py)).
  Configs name `max_tokens` and `effort`. The base URL is always passed, so
  `ANTHROPIC_BASE_URL` in the environment cannot redirect calls. Anthropic takes no seed,
  so the seed stays only in the response cache's key. No refusal fallback is set, so a
  refusal is reported rather than answered by another model. A provider on the default
  OpenAI API serialises as before, so registered config hashes are unchanged.
- **Key.** `ANTHROPIC_API_KEY` is a machine-level variable on the owner's PC. Source
  `.nde/claude-env.sh` (ignored by git) before a run; it also clears
  `ANTHROPIC_BASE_URL`.
- **Configs** are in [`configs/claude/`](../configs/claude/). The judge is
  `claude-fable-5-2` at high effort with the same prompt (`judge_coherence` v1) and rules
  as the OpenAI judge.
- **Spend limit.** The account's own monthly spend limit stopped every call at about
  US$20; the owner raised it, and the stopped runs resumed from the cache.

## The Claude judge passes the planted-damage check

On the 69 planted-damage pairs of `review-damage-dev` ([review.md](review.md)),
`claude-fable-5-2` preferred the undamaged story in both orders in 67 (97%), and gave the
same verdict in both orders in 67 (97%). The OpenAI judge scored 99%.

| Damage | Claude judge | OpenAI judge |
| --- | --- | --- |
| contradiction | 10 of 10 | 10 of 10 |
| flowery | 9 of 9 | 9 of 9 |
| impossible timing | 10 of 10 | 10 of 10 |
| knowledge leak | 8 of 10 | 9 of 10 |
| scene order | 10 of 10 | 10 of 10 |
| unintroduced character | 10 of 10 | 10 of 10 |
| unmotivated turn | 10 of 10 | 10 of 10 |

Run `runs/20261202T114626Z-claude-review-judges-damage-334463`.

## The thesis test, judged again by Claude

An exploratory check of Stage 2 ([stage2.md](stage2.md)); the registered result stands.
On the same 20 pairs, the Claude judge found current Story Builder better in 8, the
layered version in 5, and 7 ties. The registered OpenAI judge found 7, 7 and 6.

- **The judges never contradict each other.** In no pair did one judge pick one version
  and the other judge the other. They gave the same outcome in 13 of the 20 pairs.
- **Where both agree**, current Story Builder wins 6 pairs and the layered version 4, with
  10 ties. The thesis test's answer holds with a judge from another family: the layered
  plans did not give more coherent stories.

Run `runs/20261202T120709Z-claude-stage2-judges-74b7f6`. Because the batch now holds two
judges, `nde review compare stage2-layered-20261130` must name the judge to reproduce the
registered report: `--judge openai/gpt-6.2-sol`.

## Blueprints: Claude's reading of the turns

The version 4 and 5 blueprint stories ([blueprints.md](blueprints.md)) were encoded
again by `claude-fable-5-2` with the scene breaks marked, and its turns judge read them.

- **The turning point is robust; the ending type is not.** Both families' judges put the
  mid-story reversal between about 550 and 725 thousandths in every story. But they gave the
  same ending code in only 8 of the 16 stories. The Claude judge found 4 twists in
  version 4 (OpenAI: 7) and 5 in version 5 (OpenAI: 4). Both call *The Interlopers* a twist.
- **The round trip's pass criteria fit the OpenAI encoder.** The Claude encoder fails the
  round trip on *The Interlopers* itself (main reversal and major reveals), so a Claude
  encoding cannot be read against the OpenAI one.
- **So the round trip's exact ending check is too strict for these stories.** Which kind
  of ending a story has depends on the model reading it, even though both agree where its
  turns fall.

Round trips `runs/blueprints/roundtrip-claude-v4-breaks` and `-v5-breaks`; turns check
`runs/blueprints/turns-claude`.

## Claude as the writer

The 10 development briefs were written again by current Story Builder (the continuity
pipeline, same settings and seed) with `claude-opus-5-5` and with `claude-fable-5-2` as
every role, at medium effort. Each was compared with the `gpt-6.1-sol` stories of
`runs/20261129T224034Z-layered-gate-dev-v1-e9dc7c` (condition `continuity`). Both judges
read every pair in both orders, and a writer wins a pair only when both judges prefer it in
both orders.

| Writer against `gpt-6.1-sol` | Claude wins | `gpt-6.1-sol` wins | Ties | Cost per story | Words |
| --- | --- | --- | --- | --- | --- |
| `claude-fable-5-2` | 3 | 0 | 7 | US$2.04 | 2,180-2,240 |
| `claude-opus-5-5` | 2 | 3 | 5 | US$1.68 | 2,180-2,310 |
| `gpt-6.1-sol` (for reference) | | | | US$0.43 | 1,990-2,030 |

- **Fable 5.2 never lost a pair** and won 3, the only writer change so far without a loss.
  Even the OpenAI judge preferred it more often than its own family's writer (3 to 2).
- **Opus 5.5 is no better than `gpt-6.1-sol`.** The panel splits 2 to 3.
- **Each judge leans to its own family's writer.** Judged alone, the Claude judge
  preferred Opus 6 to 3 and Fable 6 to 1; the OpenAI judge preferred `gpt-6.1-sol` to Opus
  6 to 2. The judges picked opposite winners in 3 Opus pairs and 1 Fable pair, but never in
  the thesis test, where one writer wrote both versions. So comparisons between writers
  of different families need judges from both.
- **Caveats.** Both Claude writers ran about 10% over the 2,000-word target, and many
  stories used all four length attempts; a longer story may read as fuller. Fable costs
  nearly five times as much per story. Ten pairs is a small sample.

Writer runs `runs/20261202T121550Z-claude-writers-opus-dev-e5e302` and
`runs/20261202T121550Z-claude-writers-fable-dev-6b0ed2`; batches `claude-writers-opus-dev`
and `claude-writers-fable-dev`, judged with
[`writers-opus-judges.yaml`](../configs/claude/writers-opus-judges.yaml) and
[`writers-fable-judges.yaml`](../configs/claude/writers-fable-judges.yaml) (each needed
three runs under the US$3 per-run cap; the reruns resume from the cache).

## Spend and next steps

The trial spent US$64.47 of Anthropic credit (Fable US$47.68, Opus US$16.79) and under
US$2 of OpenAI judging. The [blueprint format study](blueprint-format.md) then used US$18.83
more, for US$83.30 of Anthropic credit in all.

- Keep a two-family judge panel for any comparison of writers from different families.
- If Fable's cost is acceptable, a registered test of Fable 5.2 as the writer on new
  briefs, with its length held to the target, would show whether its edge is real. That
  needs Anthropic credit and the owner's approval.
