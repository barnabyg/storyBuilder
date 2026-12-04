# Blueprint format study

**Status:** exploratory, run on 2 December 2026 with the owner's remaining Anthropic credit
([issue 118](https://github.com/barnabyg/storyBuilder/issues/118)). The owner asked which
parts of the [blueprint](blueprints.md) format can be improved and how much detail it needs,
and preferred promising directions over statistical certainty. All results come from AI
encoders and AI judges; no person read the stories. Samples are small: one encoding per
story and model family, and 8 decoded stories per condition.

A blueprint serves two purposes: analysing many stories for the patterns of successful ones,
and decoding a new story from a structure. For analysis, a field is useful only if two
independent encoders record it the same way; otherwise the analysis measures the encoder.
For decoding, a field is worth its place only if it changes the story.

## How agreement was measured

Each story was encoded by `gpt-6.2-sol` (OpenAI, medium reasoning) and by
`claude-fable-5-2` (Anthropic, medium effort), and by OpenAI a second time with another
seed. `nde blueprints agree` compares two encodings of the same text field by field
([`draft.py`](../src/nde/blueprints/draft.py)): positions match within 100 thousandths,
scene breaks within 50, and reveals, details and turns are matched both ways. SBF1's nine
scene roles are folded into six (complication and escalation become *rising*, reversal and
revelation *turn*, resolution and coda *resolution*), so both formats are compared alike.

Two encodings from the same family with different seeds agree on nearly every field, so
that is no test of a field. Encoders from two families are the real test.

## SBF1 on decoded stories

The 16 decoded stories of blueprint versions 4 and 5, with the scene breaks marked, had
already been encoded by both families. Agreement between families: scene breaks 89 to
96%, main reversal 88 to 100%, but scene roles 52 to 64%, climax 50 to 75%, ending code 38
to 62% and major reveals 63 to 68%. On the same story, the OpenAI encoder recorded 26 to
43 reveals and 12 to 21 planted details; the Claude encoder 9 to 10 and 8 to 10. The amount
of detail was the encoder's choice, not the story's.

## Published stories: SBF1 and two drafts

Eleven short stories from the pattern pilot's corpus
([`manifest.format-study.yaml`](../data/manifest.format-study.yaml)), with twist, epiphany
and horror endings, were encoded in SBF1 and in two drafts of a new format.

**Draft 1** ([prompt](../prompts/blueprint_draft/v1.yaml)) records:

- the central question: its kind (goal, danger, relationship, truth, choice), what opposes
  the protagonist, and where it is raised and answered;
- the ending as five plain answers instead of one label: answered or not, the outcome for
  the protagonist, whether something late recasts the story, whether the outcome is
  self-caused, and whether it defeats the protagonist's intent;
- one to four typed turns (fortune, relationship, knowledge, decision), better or worse,
  sized 1 to 3, one marked as the main turn, with the twist kept apart from it;
- six scene functions instead of nine;
- only key reveals (those that change a goal, a plan or the central question) and at most
  four payoffs, under stated rules.

**Draft 2** ([prompt](../prompts/blueprint_draft/v2.yaml)) splits the late recast into a
*late reveal* (a held-back fact comes out: a twist) and a *realisation* (the protagonist sees
things anew: an epiphany), starts scenes only at changes of time or place, ranks the
question's kinds, and limits payoffs to concrete details planted in the first half.

Agreement between the two families:

| Field | SBF1 | Draft 1 | Draft 2 |
| --- | --- | --- | --- |
| Scene breaks | 73% | 80% | 86% |
| Scene roles (six) | 68% | 68% | 71% |
| Climax | 82% | 82% | 91% |
| Main reversal or main turn | 73% | 82% | 73% |
| All turns | | 87% | 89% |
| Ending code | 91% | 73% | 73% |
| Key or major reveals | 65% | 89% | 83% |
| Planted details or payoffs | 70% | 52% | 57% |
| Viewpoint | 73% | 82% | 73% |
| Protagonist changes | 91% | 82% | 82% |
| Ending: answered, outcome, defeats intent | | 100% each | 100% each |
| Ending: self-caused | | 91% | 100% |
| Ending: late recast | | 73% | |
| Ending: late reveal (twist) | | | 91% |
| Ending: realisation (epiphany) | | | 73% |
| Question kind | | 64% | 64% |
| Opposition | | 82% | 82% |
| Where the question is answered | | 100% | 82% |

Draft 2 was revised after seeing draft 1's results on these stories, so it was checked on
the 14 other corpus stories ([`manifest.format-holdout.yaml`](../data/manifest.format-holdout.yaml)),
which are longer and were not used to revise it:

| Field, held-out stories | SBF1 | Draft 2 |
| --- | --- | --- |
| Scene breaks | 73% | 75% |
| Scene roles (six) | 69% | 72% |
| Climax | 100% | 86% |
| Main reversal or main turn | 71% | 57% |
| All turns | | 85% |
| Ending code | 79% | 86% |
| Key or major reveals | 68% | 84% |
| Planted details or payoffs | 65% | 65% |
| Viewpoint | 57% | 93% |
| Protagonist changes | 100% | 86% |
| Ending: answered | | 100% |
| Ending: late reveal (twist), realisation (epiphany) | | 93% each |
| Ending: self-caused | | 86% |
| Ending: outcome, defeats intent | | 79% each |
| Where the question is answered | | 93% |
| Question kind, main turn's kind | | 64% each |
| Opposition | | 71% |

What the two sets of stories show:

- **Rules for what counts work.** With "only facts that change a goal, a plan or the
  central question", both families record 2 to 6 key reveals per story, and agree on 83 to
  89% of them. Under SBF1 one encoder recorded 1 to 23 major reveals per story, the other 1
  to 6.
- **The ending is best recorded as answers, with twist and epiphany apart.** Whether the
  question is answered, and whether a late reveal or a realisation ends the story, agree on
  91 to 100%. SBF1 has no epiphany: its encoders called *Araby*, *Miss Brill* and *Hands*
  "against hope", and draft 1's single *late recast* could not tell a twist from an
  epiphany.
- **Turns are reliable; which turn is main is not.** Both families find the same turns (85
  to 89%) but pick different ones as the main turn (57 to 82%). *The Interlopers* shows why:
  one encoder calls the falling tree the main turn, the other the reconciliation.
- **Scenes remain the weak unit.** A strict rule (a new scene only at a change of time or
  place) raised scene-break agreement on the short stories (73 to 86%) but not on the long
  ones (75%), and it leaves single-setting stories with two scenes: *The Interlopers* and
  *Miss Brill*. On long stories one family still finds twice as many scenes as the other.
- **Categories of meaning are not reliable yet.** The question's kind, the opposition and
  the main turn's kind agree on only 64 to 82%.
- **Payoffs are unreliable in every version** (52 to 70%), even capped at four.

## How much detail the decoder needs

*The Interlopers*' SBF1 blueprint (59 lines) was cut to two smaller ones and decoded with
the same briefs (03 and 08), seeds, writer (`gpt-6.1-sol`) and notes (version 4) as the
full blueprint's eight version 4 stories:

- **core** ([`interlopers-core.sbf`](../data/blueprints/interlopers-core.sbf), 16 lines):
  the scenes, character entries, main reversal, climax, ending, and the twist's reveal;
- **major** ([`interlopers-major.sbf`](../data/blueprints/interlopers-major.sbf), 22
  lines): the core and the other major reveals.

Each was compared with the full blueprint's story for the same brief and repeat, by both
judges in both orders ([`judges-core.yaml`](../configs/blueprints/format/judges-core.yaml));
a version wins only when both judges prefer it in both orders. Each story was also encoded
again (OpenAI, encoder v2, scene breaks marked) and compared with the full blueprint.

| Measure, 8 stories each | Full | Major | Core |
| --- | --- | --- | --- |
| Coherence against full: wins, losses, ties | | 1, 1, 6 | **6, 0, 2** |
| Claude judge alone | | 4, 1, 3 | 8, 0, 0 |
| OpenAI judge alone | | 1, 4, 3 | 6, 2, 0 |
| Main reversal within 100 of the source | 7 | 3 | 6 |
| Climax within 100 | 7 | 6 | 7 |
| Ending a twist, as the source | 2 | 4 | 2 |
| Scene roles matched, of 48 | 37 | 19 | 22 |
| Planted details matched, of 96 | 81 | 54 | 46 |
| Major reveals matched, of 56 | 41 | 39 | 37 |
| Words, average | 2,039 | 1,991 | 1,989 |

- **The core blueprint gave more coherent stories.** Both judges preferred the core
  stories; neither preferred the full blueprint's in more than two pairs. The stories are
  no longer, so length does not explain it. The full blueprint's notes ask the writer for
  about 40 content-free events ("A fact comes out to the reader; it changes how the story
  is understood") in 2,000 words, and fitting them in seems to cost coherence.
- **The core keeps the big structure.** The main reversal and climax stayed in place as
  often as with the full blueprint, and the major reveals came out nearly as often without
  being asked for.
- **It loses the scene-level detail.** Scene roles matched far less often (22 of 48 against
  37), and planted details halved. But about half the source's details turn up even with no
  instruction to plant them (46 of 96), so the planted-details check says less than it
  seemed to.
- **Adding the major reveals back helped nothing.** The major blueprint lost the main
  reversal more often (3 of 8) and was no more coherent than the full one.

## Meaning for the decoder

SBF1's notes say where things happen but not what they mean ("a fact comes out", "the main
reversal"). The full blueprint was decoded again with **meaning notes** added to the
planner's notes and every scene's brief: the central question's kind and opposition, the
ending's answers, and each turn's kind, direction and size, all in codes with no content
([`interlopers-meaning.txt`](../data/blueprints/interlopers-meaning.txt), made by
`nde blueprints draft-notes` from Claude's draft 1 encoding of *The Interlopers*).

| Measure, 8 stories each | Full | Full with meaning |
| --- | --- | --- |
| Coherence: wins, losses, ties (both judges) | 6 | 1 (1 tie) |
| Claude judge alone | 7 | 1 |
| OpenAI judge alone | 6 | 1 (1 tie) |
| Main reversal within 100 of the source | 7 | 2 |
| Climax within 100 | 7 | 8 |
| Scene roles matched, of 48 | 37 | 28 |

- **Meaning notes made the stories worse, and less faithful.** Both judges preferred the
  stories without them, and the main reversal moved in six of eight.
- **A likely cause is conflict.** The notes call the central question a danger question
  against nature, which the briefs' content does not supply, and they name the
  reconciliation (75%) as the main turn while SBF1 puts the main reversal at 68%. The writer
  had to reconcile two descriptions of one structure with a brief about something else.
  No judge's reasons were recorded, so this is a guess.

## Core blueprints against current Story Builder

The core is better than the full blueprint, but is it better than no blueprint? The cores
of four more corpus stories ([`core.sbf` files](../data/blueprints/core/), made by
`nde.blueprints.decode.core` from their SBF1 encodings) were decoded on dev briefs 01, 04
and 07 ([`decode-corpus-cores.yaml`](../configs/blueprints/format/decode-corpus-cores.yaml)),
and each story was compared with current Story Builder's story for the same brief and
seed (`runs/20261129T224034Z-layered-gate-dev-v1-e9dc7c`). *The Interlopers*' core stories
for briefs 03 and 08 (first repeat) were compared the same way.

The owner's OpenAI account was nearly empty, so the run was stopped after 10 of the 12
stories (two briefs each for *The Open Window* and *Désirée's Baby*), and the pairs were
judged by Claude alone. One writer, `gpt-6.1-sol`, wrote both sides of every pair, and in
the thesis test the two judges never contradicted each other on such pairs.

| Core blueprint | Scenes | Core wins | Story Builder wins | Ties |
| --- | --- | --- | --- | --- |
| *The Interlopers* (briefs 03, 08) | 6 | 1 | 0 | 1 |
| *The Cask of Amontillado* | 10 | 1 | 2 | 0 |
| *The Tell-Tale Heart* | 9 | 1 | 2 | 0 |
| *The Open Window* (briefs 01, 04) | 6 | 0 | 2 | 0 |
| *Désirée's Baby* (briefs 01, 04) | 13 | 0 | 2 | 0 |
| All | | 3 | 8 | 1 |

- **Current Story Builder mostly wins.** A borrowed core beat it in only 3 of 12 pairs, and
  only *The Interlopers*' core held its own. That is the blueprint the decoder's notes were
  revised on (versions 2 to 5), so its result may not carry over.
- **Briefs matter.** Story Builder won every pair on briefs 01 and 04; both other core wins
  were on brief 07.
- **So the core's gain over the full blueprint is a smaller loss, not a gain over Story
  Builder.** A borrowed structure, even cut to its core, does not yet make a decoded story
  more coherent than Story Builder's own plan.

## Directions

These are leads from small samples, judged by AI.

1. **Decode from a small core, not a full blueprint, but expect no gain over Story Builder
   yet.** A 16-line core gave more coherent stories than the 59-line blueprint and kept
   the big turns, and more instructions (fine markers or meaning notes) made stories worse.
   But against current Story Builder, borrowed cores lost 8 of 12 pairs. A structure that
   suits the brief is worth testing. The [brief matching pilot](brief-matching.md)
   compares two fixed cores with a choice based on how much aftermath the ending needs.
   A wider library remains untested.
2. **Keep the fine layer for analysis, under rules.** Reveals and details are worth
   recording only with a rule for what counts, as in the drafts; without one, the analysis
   measures the encoder's habits. Payoffs stayed unreliable under every rule tried, so they
   may not be worth recording at all.
3. **Record the ending as answers.** Answered or open, a late reveal (twist) and a
   realisation (epiphany) are recorded the same way by both families 91 to 100% of the time,
   and an epiphany is a real ending type SBF1 lacks. The outcome and *defeats intent* are
   less stable on long stories (79%).
4. **Record turns without naming the main one.** Turn positions agree 85 to 89%; the main
   turn 57 to 82%. Size could stand in for *main*.
5. **Rethink the scene as the unit.** Scene boundaries are the least stable structural
   field on long stories, and a strict time-and-place rule leaves single-setting stories
   with two scenes. Turns may carry the structure better than scenes.
6. **Leave categories of meaning out for now.** The central question's kind, the
   opposition and turn kinds were not reliable, and as decoding notes they hurt.

A new codebook version (SBF2) is the owner's decision. None of this changes SBF1 or the
blueprints already made.

## Cost and commands

The study spent US$18.83 of Anthropic credit (encoding about US$9, judging about US$10)
and about US$15 of OpenAI calls (encoding, decoding 34 stories and the round trips; the
corpus cores alone cost US$6.89, more than expected).

```powershell
source .nde/claude-env.sh   # in Git Bash, for the Claude configs
uv run nde patterns define configs/blueprints/format/sbf1-claude.yaml
uv run nde blueprints draft-define configs/blueprints/format/draft2-claude.yaml
uv run nde blueprints agree --set sbf1-openai configs/blueprints/format/sbf1-openai.yaml --set sbf1-claude configs/blueprints/format/sbf1-claude.yaml --pair sbf1-openai sbf1-claude --out runs/blueprints/format/agreement.md
uv run nde run configs/blueprints/format/decode-core.yaml
uv run nde eval batch blueprint-depth-core --seed 2402 --from runs/20261201T232643Z-blueprint-decode-repeats-v4-4cf0f5 decoded --from runs/<core run> core
uv run nde run configs/blueprints/format/judges-core.yaml
uv run nde review compare blueprint-depth-core
uv run nde blueprints roundtrip configs/blueprints/encode-v2.yaml --blueprint data/blueprints/interlopers.sbf --run runs/<core run> --condition core --out runs/blueprints/format/roundtrip-core --scene-breaks
uv run nde blueprints draft-notes configs/blueprints/format/draft-claude.yaml interlopers --blueprint data/blueprints/interlopers-core.sbf --out data/blueprints/interlopers-meaning.txt
```

The other configs in [`configs/blueprints/format/`](../configs/blueprints/format/) follow
the same pattern: `sbf1-*`, `draft-*` and `draft2-*` encode the study stories,
`holdout-*` the held-out ones, `decode-major` and `decode-meaning` decode, and
`judges-major` and `judges-meaning` judge, and `decode-corpus-cores` with
`judges-corpus-*` test the corpus cores. Decoded runs:
`runs/20261202T160026Z-blueprint-depth-core-b41429`,
`runs/20261202T160026Z-blueprint-depth-major-bd2f78` and
`runs/20261202T162146Z-blueprint-depth-meaning-3eff2e`; the corpus cores in
`runs/20261202T172943Z-blueprint-core-corpus-cask-of-amontillado-0839ed` and
`-tell-tale-heart-cc22dd`, and `runs/20261202T181157Z-blueprint-core-corpus-two-d4d0ac`
(the finished *Open Window* and *Désirée's Baby* stories, collected from the cache).
