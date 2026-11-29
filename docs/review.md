# The AI reviewer

Stage 1b of the [plan for the original intent](original-intent-plan.md). On 29 November
2026 the owner decided that AI judges, not the owner, review the stories. Before any of
their verdicts count, the judges must show they can tell an undamaged story from one
with a known fault.

## Result

**Passed on 29 November 2026.** On 69 planted-damage pairs from the 10 development
briefs, `gpt-6.2-sol` preferred the undamaged story in both orders in 68 (99%), and gave
the same verdict in both orders in 68 (99%). It caught every pair for six kinds of
damage and 9 of 10 knowledge leaks. One flowery rewrite, on brief-06, was rejected for
running far too long, so that kind has 9 pairs.

| Damage | Judge prefers the undamaged story |
| --- | --- |
| contradiction | 10 of 10 |
| flowery | 9 of 9 |
| impossible timing | 10 of 10 |
| knowledge leak | 9 of 10 |
| scene order | 10 of 10 |
| unintroduced character | 10 of 10 |
| unmotivated turn | 10 of 10 |

Making the damaged stories cost US$4.16 and judging them US$1.70. The runs were
`20261129T195428Z-review-damage-dev-v1-79d9ae` and
`20261129T211053Z-review-judges-damage-fabc5d`, and the batch `review-damage-dev`, all
kept locally and ignored by git.

On the owner's G1 pairs, for information only, the judge agreed with the owner's
coherence winner on 2 of 3 pairs in the first G1 and 0 of 4 in the retest. On 3 of the 4
retest pairs it preferred whichever story it read first, so those count as ties. Planted
faults are clearer than the differences between two real stories: close pairs give
order-driven verdicts, which the both-orders rule turns into ties.

## Prompt refinement

The owner suggested refining the judge prompt. Version 2 (`judge_coherence` v2, with
`pairwise_answer: problems`) makes the judge list each story's problems, with quotes and
severity, before choosing, and lets it answer "no meaningful difference". It was tested
on copies of the same batches, so its verdicts did not mix with version 1's:

| Measure | v1 (forced choice) | v2 (problems first, may find no difference) |
| --- | --- | --- |
| Planted damage: undamaged story preferred in both orders | 68 of 69 (99%) | 59 of 69 (86%) |
| Planted damage: same answer in both orders | 68 of 69 (99%) | 64 of 69 (93%) |
| Owner's 8 G1 pairs: same answer in both orders | 5 of 8 | 3 of 8 |

All ten of version 2's planted-damage misses were "no meaningful difference" answers.
It never preferred a damaged story, but it called single-paragraph contradictions,
impossible timing, knowledge leaks and unintroduced characters too small to matter. On
real pairs it changed its answer with the order more often, not less. **Version 1 stays
the judge prompt.** Version 2 remains available for later experiments. Judging version 2
cost US$4.51.

## The judge

One judge reads each pair of stories in both orders: OpenAI `gpt-6.2-sol` at high
reasoning effort. The stories are written by `gpt-6.1-sol`. The owner first allowed a
DeepSeek judge, then decided on 29 November 2026 to use a different, better OpenAI model
instead. In an early check on the G1 pairs, the DeepSeek judge often changed its verdict
when the order was swapped.

The judge answers one question, from the `judge_coherence` prompt: which story is more
coherent? Coherence means events have causes, characters act only on what they could
know and are introduced before they matter, facts stay consistent, time passes
believably, setups pay off, and the prose keeps events clear. The judge ignores
originality and sees only the story text, never a plan or the method that wrote it.

**The judge prefers a story only when it prefers it in both orders.** Anything else,
including a missing or invalid verdict, is a tie. Stage 2 uses the same rule. The code
supports a panel of several judges, where every judge must agree in both orders.

The judge shares the OpenAI model family with the writer. The judge configs waive the
family rule explicitly, and every judge report says so.

## Planted damage

The `planted_damage` pipeline reproduces a finished continuity story from the response
cache, then plants one known fault. Every other paragraph stays exactly as it was.

| Damage | What changes |
| --- | --- |
| `scene_order` | two neighbouring middle scenes swap places (no model call) |
| `unintroduced_character` | a new named person suddenly takes part, never introduced |
| `knowledge_leak` | a character acts on a fact the story reveals only two or more scenes later |
| `impossible_timing` | something takes a clearly impossible length of time |
| `contradiction` | a later paragraph contradicts a concrete fact from the first scene |
| `unmotivated_turn` | the last scene's turn comes from luck or nowhere |
| `flowery` | three paragraphs of one middle scene are rewritten in an overwritten style |

`damage.json` beside each damaged story records the change.

## Pass rule

On the 10 development briefs, with all seven kinds of damage (70 pairs):

- the judge prefers the undamaged story, in both orders, in **at least 90%** of pairs;
  and
- the judge gives the same verdict in both orders in **at least 90%** of pairs.

The plan also mentioned asking the judges again. Asking again with the same prompt and
seed would come from the response cache, so the order swap is the consistency test.

If the judge fails after one round of fixes, AI-only reviewing is not trustworthy enough
for the thesis test, and the plan's fail action applies.

The report also shows, for information only, how often the judge agrees with the owner's
recorded coherence scores in the two G1 batches. Those scores were swayed by reading
order, so they do not decide anything.

## Commands

```powershell
uv run nde run configs/review-damage-dev.yaml
uv run nde review damage-batch runs/<that run> --name review-damage-dev --damaged damaged-scene_order damaged-unintroduced_character damaged-knowledge_leak damaged-impossible_timing damaged-contradiction damaged-unmotivated_turn damaged-flowery
uv run nde run configs/review-judges-damage.yaml
uv run nde review damage-report review-damage-dev
```

```powershell
uv run nde run configs/review-judges-g1.yaml
uv run nde review agreement g1-20261030-b
uv run nde run configs/review-judges-g1-retest.yaml
uv run nde review agreement g1-retest-20261030
```

`nde review compare NAME` counts each version's judged wins and the ties in an ordinary
two-version batch built with `nde eval batch`, such as the Stage 1a gate. Its key is read
without closing the batch, so use it only on batches no person reads.

Each report command takes `--judge PROVIDER/MODEL`, repeatable, to count only those
judges. Without it, every judge that has judged the batch counts, so name the judge when a
batch also holds verdicts from earlier judges, as the G1 batches do:

```powershell
uv run nde review agreement g1-20261030-b --judge openai/gpt-6.2-sol
```

`damage-report` exits 1 if the judge does not pass. Each report command writes its
result as JSON and Markdown into the batch folder. Nobody reads the planted-damage batch,
so its key is read without closing it.
