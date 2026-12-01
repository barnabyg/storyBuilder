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

Pending.
