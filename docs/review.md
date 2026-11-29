# The AI reviewer

Stage 1b of the [plan for the original intent](original-intent-plan.md). On 29 November
2026 the owner decided that AI judges, not the owner, review the stories. Before any of
their verdicts count, the judges must show they can tell an undamaged story from one
with a known fault.

## The panel

Two judges read each pair of stories in both orders: OpenAI `gpt-6.1-sol` at medium
reasoning effort, and DeepSeek `deepseek-v4-pro` with thinking on. They answer one
question, from the `judge_coherence` prompt: which story is more coherent? Coherence
means events have causes, characters act only on what they could know and are
introduced before they matter, facts stay consistent, time passes believably, setups
pay off, and the prose keeps events clear. Judges ignore originality and see only the
story text, never a plan or the method that wrote it.

**The panel prefers a story only when both judges prefer it in both orders.** Anything
else, including a missing or invalid verdict, is a tie. Stage 2 uses the same rule.

The OpenAI judge shares a model family with the OpenAI models that write the stories.
The judge configs waive the family rule for it explicitly, and every judge report says
so. The DeepSeek judge is from another family.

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
| `flowery` | three neighbouring paragraphs are rewritten in an overwritten style |

`damage.json` beside each damaged story records the change.

## Pass rule

On the 10 development briefs, with all seven kinds of damage (70 pairs):

- the panel prefers the undamaged story in **at least 90%** of pairs; and
- each judge gives the same verdict in both orders in **at least 90%** of pairs.

The plan also mentioned asking the judges again. Asking again with the same prompt and
seed would come from the response cache, so the order swap is the consistency test.

If the panel fails after one round of fixes, AI-only reviewing is not trustworthy enough
for the thesis test, and the plan's fail action applies.

The report also shows, for information only, how often the panel agrees with the owner's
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

`damage-report` exits 1 if the panel does not pass. Each report command writes its
result as JSON and Markdown into the batch folder. Nobody reads the planted-damage batch,
so its key is read without closing it.
