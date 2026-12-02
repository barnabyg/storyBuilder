# The pattern pilot

Stage 2b of the [plan for the original intent](original-intent-plan.md), organised by the
owner on 30 November 2026 and tracked in
[issue 115](https://github.com/barnabyg/storyBuilder/issues/115). It tests the proposal's
premise: that a story structure based on the patterns of successful stories gives better
stories. Stage 2 tested only structure the AI invented by itself.

The owner's three steps:

1. Break down 20–30 well-regarded public-domain short stories into structural
   definitions, and analyse those definitions for structural rules.
2. Propose a structure that follows the analysis, then add the text to it.
3. Generate a new story.

## Step 1: structural definitions and the rulebook

**The stories.** [`data/manifest.patterns.yaml`](../data/manifest.patterns.yaml) lists 25
stories by 16 authors, among them Poe, Chekhov, Maupassant, Joyce, Mansfield, Chopin,
Saki, London, Kipling and Conrad. Each is a line range inside a checksummed Project
Gutenberg file. The three stories the owner reviewed in October, and their authors, are
left out: they are the answer key below.

**The definitions.** A structural definition records a story's skeleton, not its words:
its scenes and what each does, tension at each scene's start and end, when characters
enter, what is revealed to whom and when, which planted details pay off where, the main
reversal, the climax and the kind of ending. The model cites paragraph numbers, and code
turns each into a position: the share of the story's words that come before it.

**The answer key.** Before any definition counts, the model maps the owner's three
approved stories from scratch, and code compares the result with the approved breakdowns.
The pass criteria were fixed in code before the first run. Result on 1 December 2026,
**passed**:

| Measure | Matched | Needed |
| --- | --- | --- |
| Scene breaks | 18 of 20 (90%) | 60% |
| Character entries | 11 of 12 (92%) | 70% |
| Setups, payoffs and reveals | 17 of 18 (94%) | 50% |

**The rulebook.** Code measures every definition and states, for each measure, the range
most stories fall in and how many do, or how many stories share a feature. A model adds
observations the measures miss; those are marked as its own reading and never used to
check a structure. The rulebook is saved in
[`data/patterns/rulebook.md`](../data/patterns/rulebook.md) and `rulebook.json`.

## Step 2: a structure, then text

The `patterned` pipeline:

1. **Skeleton.** The planner proposes a structure for the brief from the rulebook, with
   no content: each scene's function, share of the length, tension, purpose, entrances
   and reveals, and the setups with where they are planted and paid off. Code measures
   the skeleton as it measured the stories, and sends it back until it falls within the
   rulebook's checked ranges, give or take 5% for positions, and has its common features.
2. **Fill.** The planner turns the skeleton into a continuity plan for the brief, with
   one planned scene for each skeleton scene.
3. **Write.** Story Builder's writer writes each scene with its structure as notes and
   its share of the length as its word target. The continuity checks and repair follow.

## Step 3: the pilot comparison

The pattern-based version writes a story for each of the 10 development briefs. The
[validated judge](review.md) compares each with current Story Builder's story for the same
brief. Under the standing rule ([`agents/test-costs.md`](agents/test-costs.md)), a full
test on held-out briefs follows only if the pilot gives at least a 50% chance of passing.

## Commands

```powershell
uv run nde patterns fetch
uv run nde patterns answer-key configs/patterns/define.yaml --out runs/patterns/answer-key
uv run nde patterns define configs/patterns/define.yaml
uv run nde patterns analyse configs/patterns/define.yaml --out data/patterns
uv run nde run configs/patterns/pilot-dev.yaml
uv run nde eval batch pattern-pilot-dev --from runs/<last run> continuity --from runs/<last run> patterned
uv run nde run configs/patterns/pilot-judges.yaml
uv run nde review compare pattern-pilot-dev
```

Every run is capped at US$3. Run `define` or the pilot again after a budget stop; saved
definitions and written stories are reused at no cost.

## Result

**The rulebook**, from 25 definitions costing US$1.54. Nearly all the stories open calm
with a setup scene (24 of 25), hold back at least one fact (25 of 25), have a main
reversal (24 of 25) and a major reveal in the last fifth (24 of 25). In most, the first
turn comes by a quarter of the way through, the climax and the tension peak come from
about 72% onwards, tension eases at least once before the peak, and planted details run
at 2.5 to 6.2 per 1,000 words and pay off a third to a half of the story later. Half end
ironically; 3 of 25 end as hoped.

**The pilot**, on 1 December 2026, judged by AI (gpt-6.2-sol, `judge_coherence` v1, both
orders). Stories: run `20261201T130206Z-pattern-pilot-dev-v1-6be84d`; judging: run
`20261201T140624Z-pattern-pilot-judges-15668c`, batch seed 2101.

| Version | Wins |
| --- | --- |
| Pattern-based (`patterned`) | 7 |
| Current Story Builder (`continuity`) | 0 |
| Tie | 3 |

All 20 stories finished within the length tolerance. Each of the three ties is the judge
preferring whichever story it read first, so it could not separate those pairs; the
pattern-based version lost none. Stage 2's richer AI-invented structure won 6 of 10 on
the same briefs, lost 1 and tied 3, then won 7 of 20 on the held-out briefs.

**Chance of passing.** Under the standing rule, 7 wins of 10 give a **39%** chance of 15
wins of 20 on held-out briefs: below the 50% needed to register the full test on the
rule alone. That decision goes to the owner.

**Cost.** About US$7.60 of the US$20 approved: definitions and the answer key about
US$1.70, the pattern-based stories about US$5.55 over two capped runs (the current
version's stories came from the cache), and judging US$0.34. The pattern-based version
costs about US$0.54 a story at list price, against US$0.43 for the current version.

A full test on the 20 held-out briefs with Stage 2's seed would reuse Stage 2's
current-version stories from the cache, so it would pay only for 20 pattern-based stories
and the judging: about US$12.

**What followed.** The owner asked for [blueprints](blueprints.md): a coded record of one
story's structure, encoded and decoded, as a step towards encoding many stories.
