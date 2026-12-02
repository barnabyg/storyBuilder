# Blueprints

[Issue 118](https://github.com/barnabyg/storyBuilder/issues/118), agreed with the owner on
1 December 2026 after the [pattern pilot](patterns.md). A **blueprint** records a story's
structure in codes and numbers, with no story content, so that many stories can later be
encoded and their blueprints analysed for the patterns of successful stories. A new story
can also be decoded from a blueprint. The terms are defined in
[`GLOSSARY.md`](../GLOSSARY.md).

In the owner's words: *"I want to capture a meta data representation of a book structure
rather than concrete writing."*

## The codebook, SBF1

Every blueprint names the codebook version it uses. A new version is released only
deliberately. The codes are in [`src/nde/blueprints/codebook.py`](../src/nde/blueprints/codebook.py).

| Group | Codes |
| --- | --- |
| Scene roles | `SU` setup, `II` inciting incident, `CO` complication, `ES` escalation, `RV` reversal, `RN` revelation, `CL` climax, `RE` resolution, `CD` coda |
| Markers | `SC` scene, `EN` character enters, `PL` detail planted, `PO` detail pays off, `RL` reveal, `MR` main reversal, `CX` climax |
| Characters | role letter and number in order of entry: `P1` protagonist, `A1`, `A2` antagonists, `L1` ally, `O1` other |
| Learners | a character's code, `R` the reader, or `U` someone the encoder named but the code could not identify |
| Payoffs | `F` fulfilled, `R` reversed, `I` ironic |
| Reveal flags | `W` held back until now, `M` major: it changes how the story is understood |
| Viewpoint | `V1` first person, `VC` close third, `VD` distant third, `VS` shifting |
| Ending | `EH` as hoped, `EX` against hope, `EI` ironic, `EO` open, `ET` twist |
| Time skipped before a scene | `J0` none, `J1` minutes, `J2` hours, `J3` days, `J4` weeks or more |
| Protagonist changes | `C1` yes, `C0` no |

## The blueprint format

Positions are whole thousandths of the way through the story by word count: 0 is the
start and 1000 the end. A point 1,000 words in is position 500 in a 2,000-word story
and 100 in a 10,000-word story. The word count is the only absolute figure.

The start of *The Interlopers*' blueprint,
[`data/blueprints/interlopers.sbf`](../data/blueprints/interlopers.sbf):

```text
SBF1 W2139 VS ET C1                          codebook, words, viewpoint, ending, change
SRC interlopers                              the story it was encoded from
ENC openai/gpt-6.2-sol pattern_structure@1   the encoder: model and prompt
SC 0-181 SU 1>2 J0                           scene 0-181: setup, tension 1 to 2
EN 0 P1                                      the protagonist enters
PL 0 #1                                      detail 1 planted
RL 0 R W M                                   a major reveal to the reader, held back
```

The same blueprint flattens to one row per marker, for analysis across many blueprints:
[`data/blueprints/interlopers.csv`](../data/blueprints/interlopers.csv).

## Encoding

A model reads the story with numbered paragraphs and records its structural definition,
as in the [pattern pilot](patterns.md), whose encoder passed the check against the owner's
approved breakdowns. Code then turns the definition into a blueprint: it converts
paragraph numbers to positions, names to role codes, and drops every summary, fact and
detail. *The Interlopers* was encoded from its saved definition with no model calls.

## Decoding

The `decoded` pipeline writes a new story from a blueprint and a brief:

1. Code describes the blueprint in plain structural notes, scene by scene: each scene's
   role, share of the length and tension, and each marker in it with where in the scene
   it falls (at the start, early, midway, late or at the end).
2. The planner fills the notes with the brief's content, one planned scene per blueprint
   scene, with the pattern pilot's fill prompt.
3. Story Builder's writer writes each scene with its notes and its share of the brief's
   length; the continuity checks and repair follow.

## The round trip

Each decoded story is encoded again, and code compares the new blueprint with the source.
The pass criteria were fixed in code before the first round trip
([`roundtrip.py`](../src/nde/blueprints/roundtrip.py)):

| Measure | Matched when | Needed |
| --- | --- | --- |
| Scene breaks | a new scene starts within 50 | 60% |
| Scene roles | the new scene at the source scene's middle has its role | 60% |
| Climax | within 100 | yes |
| Main reversal | within 100, or absent in both | yes |
| Ending | same code | yes |
| Planted details | planted and paid off within 100 of a source detail | 50% |
| Major reveals | a new major reveal within 100 | 50% |

Viewpoint, protagonist change and character entries are reported but not required. For
reference, the source story is also encoded a second time with another seed: two
encodings of the same story differ too, and decoded stories should be read against that.
With `--scene-breaks`, a break line marks where each written scene starts before the
decoded story is encoded; `--seed` encodes with another seed than the config's.

## Commands

```powershell
uv run nde blueprints encode configs/patterns/define.yaml interlopers --out data/blueprints
uv run nde run configs/blueprints/decode-dev.yaml
uv run nde blueprints roundtrip configs/patterns/define.yaml --blueprint data/blueprints/interlopers.sbf --run runs/<last run> --condition decoded --out runs/blueprints/roundtrip
uv run nde eval batch blueprint-decode-dev --from runs/<last run> continuity --from runs/<last run> decoded
uv run nde run configs/blueprints/judges.yaml
uv run nde review compare blueprint-decode-dev
uv run nde run configs/blueprints/decode-repeats.yaml
uv run nde run configs/blueprints/decode-repeats-v2.yaml
uv run nde run configs/blueprints/decode-repeats-v4.yaml
uv run nde run configs/blueprints/decode-repeats-v5.yaml
uv run nde blueprints roundtrip configs/blueprints/encode-v2.yaml --blueprint data/blueprints/interlopers.sbf --run runs/<v4 run> --condition decoded --out runs/blueprints/roundtrip-repeats-v4-enc2
uv run nde blueprints roundtrip configs/blueprints/encode-v2.yaml --blueprint data/blueprints/interlopers.sbf --run runs/<v4 run> --condition decoded --out runs/blueprints/roundtrip-repeats-v4-breaks --scene-breaks
uv run nde blueprints roundtrip configs/blueprints/encode-v2.yaml --blueprint data/blueprints/interlopers.sbf --run runs/<v4 run> --condition decoded --out runs/blueprints/roundtrip-repeats-v4-breaks-s2610 --scene-breaks --seed 2610
uv run nde blueprints turns configs/blueprints/turns.yaml --blueprint data/blueprints/interlopers.sbf --condition decoded --out runs/blueprints/turns --set v2 runs/<v2 run> runs/blueprints/roundtrip-repeats-v2 --set v3 runs/<v3 run> runs/blueprints/roundtrip-repeats --set v4 runs/<v4 run> runs/blueprints/roundtrip-repeats-v4
uv run nde blueprints turns configs/blueprints/turns.yaml --blueprint data/blueprints/interlopers.sbf --condition decoded --out runs/blueprints/turns-v5 --set v4 runs/<v4 run> runs/blueprints/roundtrip-repeats-v4-breaks --set v5 runs/<v5 run> runs/blueprints/roundtrip-repeats-v5-breaks
uv run nde blueprints roundtrip configs/patterns/define.yaml --blueprint data/blueprints/interlopers.sbf --run runs/<last run> --condition decoded --out runs/blueprints/roundtrip-repeats
```

## Result

### Version 1: the brief sets the ending

On 1 December 2026, *The Interlopers*' blueprint was decoded with briefs 03 and 08, the
development briefs whose endings are a twist like the source's. Stories: run
`20261201T145926Z-blueprint-decode-dev-v1-33fb53`. Round trip:
`runs/blueprints/roundtrip/roundtrip.md`. Judging: run
`20261201T153045Z-blueprint-decode-judges-5a67b7`, batch seed 2102. Cost: US$1.35 in
all, US$1.09 of it for the two decoded stories.

**The format works.** *The Interlopers* was encoded from its saved definition with no
model calls. Its blueprint reads back exactly from the text form, flattens to 56 rows,
and contains no names, summaries or facts.

**Decoding works mechanically.** Both briefs gave a six-scene plan, one scene per
blueprint scene, and both stories came within the length tolerance at the first attempt.

**The round trip did not pass for either story** under the criteria fixed beforehand:

| | Brief 03 | Brief 08 | Source encoded again |
| --- | --- | --- | --- |
| Source scene breaks found | 5 of 5 | 5 of 5 | 5 of 5 |
| New breaks near a source break (reported only) | 5 of 9 | 11 of 22 | 5 of 6 |
| Scene roles | 1 of 6 | 2 of 6 | 4 of 6 |
| Climax | yes | yes | yes |
| Main reversal | no | no | yes |
| Ending | yes | no | yes |
| Planted details | 10 of 12 | 11 of 12 | 9 of 12 |
| Major reveals | 7 of 7 | 3 of 7 | 6 of 7 |
| **Passed** | no | no | yes |

What held: the climax, the planted details and where they pay off, and, for brief 03,
the major reveals. What did not:

- **The main reversal moved.** *The Interlopers*' main reversal comes at 683, when the
  enemies become friends; its twist, the wolves, is the climax at the end. In both
  decoded stories the encoder found the main reversal at about 900 instead: the brief's
  own twist ending. Both plans did put a reversal in scene 4 as the blueprint asked, so
  the brief's twist probably outweighed it. When decoding, the brief and the blueprint
  both shape the structure.
- **Scene roles differ.** The encoder labelled the decoded scenes with different roles,
  even where their breaks matched. Encoding the source twice agreed on 4 of 6 roles, so
  some of this is the encoder's own variation, but not all.
- **Brief 08 was split into 23 scenes.** That story was written as six scenes, but the
  encoder found many more breaks, and read its ending as "as hoped" rather than a twist.
  Matching source breaks alone would have hidden this, so the share of new breaks near a
  source break is now reported too.

**Judged by AI** (gpt-6.2-sol, both orders), each decoded story against current Story
Builder's story for the same brief: brief 03 decoded **won**, brief 08 decoded **lost**.
The losing story is also the one with the weaker round trip. In the pattern pilot, the
pattern-based version won both of these briefs. Two pairs say little about quality.

### Version 2: the blueprint owns the ending

The owner then decided that, when decoding, the blueprint sets all the structure, the
ending included, and the brief supplies only content. Every prompt in a decoded story
now sees the brief without its ending line, and an ending line from the blueprint in its
place. The same two briefs were decoded again. Stories: run
`20261201T154012Z-blueprint-decode-dev-v2-b3c0ec`. Round trip:
`runs/blueprints/roundtrip-2/roundtrip.md`. Judging: run
`20261201T161330Z-blueprint-decode-judges-154a6a`, batch seed 2103. Cost US$1.54.

| | Brief 03 | Brief 08 | Source encoded again |
| --- | --- | --- | --- |
| Source scene breaks found | 5 of 5 | 5 of 5 | 5 of 5 |
| New breaks near a source break (reported only) | 8 of 14 | 9 of 22 | 5 of 6 |
| Scene roles | 5 of 6 | 3 of 6 | 4 of 6 |
| Climax | yes | yes | yes |
| Main reversal | **yes** | **yes** | yes |
| Ending | no: ironic | no: ironic | yes |
| Planted details | 12 of 12 | 12 of 12 | 9 of 12 |
| Major reveals | 6 of 7 | 7 of 7 | 6 of 7 |
| **Passed** | no: ending | no: scene roles, ending | yes |

The main reversal is now where the blueprint puts it in both stories, every planted
detail is planted and paid off in place, and brief 03's scene roles match better than
the source's own second encoding. Only the ending failed in brief 03: the encoder read
both endings as ironic, where the source's is a twist. In both, the protagonist is
caught by her or his own part in what the story uncovers, which is ironic rather than a
twist. The decoding notes say only "Ending: twist" and never say what a twist is.

**Judged by AI:** brief 08 decoded **won**, brief 03 decoded **lost**, the reverse of
version 1. Brief 03's brief had its own twist, that the dead man arranged the scheme, and
version 2 no longer uses it; current Story Builder's story does. Letting the blueprint own
the ending can remove a brief's best idea.

### Version 3: the ending explained

The codebook now gives each ending a one-line meaning (`ENDING_MEANINGS`). For example, a
twist is a revelation held back until the end that answers the central question in a way
the reader did not expect, and an outcome the characters bring on themselves is irony,
not a twist. Decoding shows that meaning to the planner and writer, and for a twist
ending marks the last held-back major reveal as the one the ending turns on. The encoder's
prompt does not show the meanings yet. Stories: run
`20261201T163338Z-blueprint-decode-dev-v3-0c173f`. Round trip:
`runs/blueprints/roundtrip-3/roundtrip.md`. Judging: run
`20261201T170053Z-blueprint-decode-judges-c5a6a3`, batch seed 2104. Cost US$1.08.

| | Brief 03 | Brief 08 |
| --- | --- | --- |
| Scene roles | 4 of 6 | 2 of 6 |
| Main reversal | no | no |
| Ending | **yes: twist** | no: ironic |
| Planted details | 10 of 12 | 12 of 12 |
| Major reveals | 5 of 7 | 3 of 7 |
| **Passed** | no: main reversal | no: four measures |
| Judged by AI against current Story Builder | **won** | lost |

### What the three versions show

Where the encoder put the main reversal (MR) and the climax (CX), in thousandths:

| Version | Brief 03 | Brief 08 |
| --- | --- | --- |
| Source, *The Interlopers* | ending twist, MR 683, CX 1000 | |
| 1: brief sets the ending | twist, MR 927, CX 971 | as hoped, MR 898, CX 913 |
| 2: blueprint owns the ending | ironic, MR 678, CX 996 | ironic, MR 726, CX 941 |
| 3: ending explained | twist, MR 964, CX 964 | ironic, MR 943, CX 971 |

- **A twist pulls the main reversal to the end.** Whenever a decoded story ended in a
  real twist (brief 03 in versions 1 and 3), the encoder called the twist the main
  reversal. When it did not (version 2), the reversal stayed mid-story where the
  blueprint put it. *The Interlopers* has both: a mid-story reversal, as the enemies
  become friends, strong enough to stay the main one despite the wolves at the end. No
  decoded story has managed both yet.
- **Brief 03 wins when it has its twist.** Its decoded story beat current Story Builder in
  versions 1 and 3, which had a twist, and lost in version 2, which did not.
- **One story per brief per version is too few to tell change from chance.** Each version
  fixed one measure and moved another, and brief 08's scene roles went 2, 3 and 2 of 6.
  Without repeated runs, the differences between versions cannot be separated from the
  variation between two runs of the same version.

Across the three versions the trial cost US$3.97.

### Version 3, repeated

Each brief was decoded four times with version 3 (the first is version 3's own story),
and every story was encoded again. Run `20261201T182502Z-blueprint-decode-repeats-v3`;
round trip in `runs/blueprints/roundtrip-repeats`. No story passed; the reference
encoding of *The Interlopers* passed again.

| Measure | Brief 03, runs 1 to 4 | Brief 08, runs 1 to 4 | Source encoded again |
| --- | --- | --- | --- |
| Ending | twist, twist, ironic, twist | ironic in all four | twist |
| Main reversal (source 683) | 964, 947, 957, 969 | 943, 612, 954, 944 | 683 |
| Climax (source 1000) | 964, 990, 982, 871 | 971, 969, 945, 995 | 1000 |
| Scenes (source 6) | 9, 9, 11, 10 | 16, 15, 16, 13 | 7 |
| Scene roles, of 6 | 4, 2, 1, 2 | 2, 0, 2, 2 | 4 |
| Planted details, of 12 | 10, 10, 11, 12 | 12, 12, 11, 9 | 9 |
| Major reveals, of 7 | 5, 5, 5, 3 | 3, 5, 2, 7 | 6 |

- **The misplaced main reversal is not chance.** In 7 of 8 stories the encoder put the
  main reversal in the last tenth, where the source has it at two-thirds. Version 3's
  change, which marks the twist, probably caused this: in version 2, without the mark,
  both stories had it in the right place. That was one story each, so it is likely but
  not proven.
- **Brief 08 never gets its twist.** All four of its stories were encoded as ironic. Brief
  03 got a twist in three of four. So the ending depends on the brief, not just the
  blueprint.
- **The encoder finds too many scenes in decoded stories.** Each was written as 6 scenes,
  but encoding found 9 to 16, brief 08 the most; the source encoded again had 7. Every
  source scene break is still there, but the extra breaks cut the source's scenes up, so
  scene roles match poorly (0 to 4 of 6). The earlier
  differences between versions in scene roles (brief 08: 2, 3 and 2) are within this
  run-to-run spread.
- **Planted details carry reliably.** 9 to 12 of 12 in every story.

The repeats cost US$3.14 to decode and US$0.32 to encode again.

### Version 2, repeated

To test whether version 3's twist mark moves the main reversal, version 2 was repeated in
the same way (`notes: 2` reproduces its prompts exactly, so its first story
per brief came from the cache). Run `20261201T210229Z-blueprint-decode-repeats-v2`;
round trip in `runs/blueprints/roundtrip-repeats-v2`. No story passed.

| Measure | Brief 03, runs 1 to 4 | Brief 08, runs 1 to 4 |
| --- | --- | --- |
| Ending | ironic, ironic, ironic, as hoped | ironic in all four |
| Main reversal (source 683) | 678, 435, 695, 940 | 726, 744, 583, 592 |
| Climax (source 1000) | 996, 959, 949, 974 | 941, 934, 964, 967 |
| Scenes (source 6) | 15, 9, 10, 8 | 23, 26, 22, 16 |
| Scene roles, of 6 | 5, 4, 3, 4 | 3, 2, 3, 2 |
| Planted details, of 12 | 12, 10, 11, 10 | 12, 11, 12, 11 |
| Major reveals, of 7 | 6, 6, 6, 5 | 7, 7, 6, 7 |

Against version 3's repeats, eight stories each:

| Measure | Version 2 | Version 3 |
| --- | --- | --- |
| Main reversal within 100 of the source | 6 | 1 |
| Twist ending | 0 | 3, all brief 03 |
| Scene roles matched, of 48 | 26 | 15 |
| Major reveals matched, of 56 | 50 | 35 |
| Planted details matched, of 96 | 89 | 87 |

- **The twist mark moves the main reversal.** Without it, the reversal stayed near
  two-thirds in 6 of 8 stories; with it, in 1 of 8. The difference is too large to be
  run-to-run variation.
- **Without the mark, no story ends in a twist.** Version 2's stories end ironically:
  the outcome follows from what the characters did. So each version gets one of the
  blueprint's two big turns and loses the other. *The Interlopers* has both, a mid-story
  reversal and a twist at the end, and no decoded story has yet managed both.
- **Version 2 follows the rest of the blueprint better.** It matched more scene roles
  and major reveals. Planted details carry equally well in both.
- **Brief 08 is cut into the most scenes either way** (16 to 26 in version 2), so its
  scene roles match worst.

The version 2 repeats cost US$3.88 to decode (one of the three capped runs was stopped
by its time limit; its US$0.81 is counted from the cached responses) and US$0.34 to
encode again.

### Version 4: two turns

Version 4 keeps version 3's ending meanings and twist mark, and tells the planner and
writer that the main reversal and the later twist are two separate turns: the main
reversal is the biggest turn in the protagonist's fortunes or relationships, and the
twist recasts it rather than replacing it (`notes: 4`). Four stories per brief, none from
the cache. Runs `20261201T221518Z` and `20261201T232643Z-blueprint-decode-repeats-v4`;
round trip in `runs/blueprints/roundtrip-repeats-v4`. No story passed.

| Measure | Brief 03, runs 1 to 4 | Brief 08, runs 1 to 4 |
| --- | --- | --- |
| Ending | ironic, as hoped, ironic, twist | ironic in all four |
| Main reversal (source 683) | 591, 592, 965, 966 | 650, 629, 644, 646 |
| Climax (source 1000) | 978, 987, 982, 785 | 993, 695, 968, 587 |
| Scenes (source 6) | 12, 11, 9, 12 | 17, 17, 20, 18 |
| Scene roles, of 6 | 3, 4, 3, 3 | 2, 1, 4, 2 |
| Planted details, of 12 | 11, 9, 10, 10 | 11, 11, 11, 11 |
| Major reveals, of 7 | 5, 5, 6, 5 | 6, 7, 7, 3 |

All three repeated versions, eight stories each:

| Measure | Version 2 | Version 3 | Version 4 |
| --- | --- | --- | --- |
| Main reversal within 100 of the source | 6 | 1 | 6 |
| Twist ending | 0 | 3 | 1 |
| Climax within 100 of the source | 8 | 7 | 5 |
| Scene roles matched, of 48 | 26 | 15 | 22 |
| Major reveals matched, of 56 | 50 | 35 | 44 |
| Planted details matched, of 96 | 89 | 87 | 84 |

- **Asking for both turns did not get both.** Version 4 kept the main reversal in place as
  often as version 2, but only one story ended in a twist, and in that story the main
  reversal moved to the end again, as in version 3. Across 24 stories, no decoded story
  has had the main reversal in place and a twist ending.
- **It cost the climax.** In three version 4 stories the climax came well before the end
  (587 to 785), close to the main reversal, which no earlier version did more than once.
- **Version 2 remains the best at following the blueprint** on every measure except the
  twist.
- **What is not known** is whether the writer cannot write both turns or the encoder does
  not see them: a twist and an ironic ending are close, and the source's own ending could
  be read either way. Nobody has read the stories to check.

Version 4 cost US$4.23 to decode and US$0.45 to encode again.

### The turns check: writer or encoder?

To find out whether the decoded stories lack the two turns or the encoder misses them,
the AI judge (gpt-6.2-sol, high reasoning) read each of the 24 repeated stories and *The
Interlopers*, and answered three questions: where the biggest mid-story reversal is, how
the ending answers the central question (with the codebook's ending meanings), and which
turn is bigger ([prompt](../prompts/blueprint_turns/v1.yaml)). A story has **both turns**
when its ending is a twist and its mid-story reversal comes at least 150 thousandths
before the ending's answer. The verdict rule was committed before the check: 2 or fewer of
the 24 with both turns would mean the stories lack them; 6 or more, that the encoder
misses them ([`turns.py`](../src/nde/blueprints/turns.py)). Results in
`runs/blueprints/turns`.

The judge found both turns in the source, so the check can tell the two apart.

| Version | Both turns (judge) | Of those, reversal within 100 of the source | Encoder called the ending a twist | Encoder put the main reversal at the end |
| --- | --- | --- | --- | --- |
| 2 | 0 of 8 | | | |
| 3 | 5 of 8 | 2 | 3 of 5 | 4 of 5 |
| 4 | 7 of 8 | 6 | 1 of 7 | 2 of 7 |

- **The verdict: the encoder misses them.** The judge found both turns in 12 of 24
  stories. The encoder called 8 of those 12 endings ironic or as hoped, and in 6 it took
  the twist for the main reversal.
- **By the judge's reading, version 4 works.** Seven of its eight stories have both turns,
  six with the main reversal where the blueprint puts it. Version 2's stories have none:
  without the ending meanings, the writer wrote irony, as the encoder said.
- **The encoder's prompt is the likely cause.** It is never told what each ending means
  (the codebook notes this), and a twist that follows a mid-story reversal is easy to
  read as irony.
- **Limits.** The judge is the encoder's model with a different prompt and more
  reasoning, so this is a second reading, not an independent one. It saw the same ending
  meanings as the version 3 and 4 writers, which may make it readier to see a twist.
  Nobody has read the stories.

The check cost US$0.46.

### Encoder version 2: the ending meanings

The encoder's prompt at version 2 ([`pattern_structure` v2](../prompts/pattern_structure/v2.yaml))
gives it the codebook's ending meanings; a test keeps the two the same. It encoded the
version 4 stories again, and the version 2 stories as a control, since the judge found no
twist in those. Config `configs/blueprints/encode-v2.yaml`; round trips in
`runs/blueprints/roundtrip-repeats-v4-enc2` and `-v2-enc2`. The pattern pilot's
definitions stay at version 1. The source encoded again with version 2 still passes: a
twist, with the main reversal at 683.

| Version 4 stories | Encoder v1 | Encoder v2 | Judge |
| --- | --- | --- | --- |
| Twist endings | 1 of 8 | 4 of 8 | 7 of 8 |
| Ending agrees with the judge | 2 of 8 | 4 of 8 | |
| Main reversal within 100 of the source | 6 of 8 | 6 of 8 | |
| Twist ending and main reversal in place | 0 | 3 | |
| Passed everything except scene roles | 0 | 3 | |

- **The ending meanings help.** The encoder found twice as many twists in the version 4
  stories, and for the first time three decoded stories (brief 03 run 2, brief 08 runs 1
  and 3) have both the twist ending and the main reversal where the blueprint puts it.
  They fail the round trip only on scene roles.
- **No false twists.** All eight version 2 stories were still encoded as ironic, as the
  judge read them.
- **Still short of the judge.** The encoder calls 3 of the judge's 7 twists ironic, and in
  2 stories it still takes the twist for the main reversal.
- **Scene roles are now the main failure.** Every decoded story is still split into far
  more scenes than were written (9 to 29 against 6). The decoded stories have many short
  paragraphs (brief 08 run 1 has 176) and nothing marks where one written scene ends, so
  the encoder starts new scenes at small shifts in time or action.

Encoding again with version 2 cost US$0.98. The blueprint trial has cost US$17.77 in all.

### Scene breaks marked

The round trip's `--scene-breaks` option puts a `* * *` line before each written scene
after the first, then encodes the story. The writer saves each scene of its last attempt,
and repairs reword, join and split paragraphs after that, so the scenes are aligned with
the finished story word by word; the break goes before the paragraph holding the scene's
first word. The marked stories are saved as `story-with-breaks.md`. The five break lines
add 15 words to about 2,000, under 1% of any position. Encoder version 2, the same version
4 stories; round trip in `runs/blueprints/roundtrip-repeats-v4-breaks`.

| Version 4 stories, encoder v2 | Unmarked | Breaks marked |
| --- | --- | --- |
| Scenes found (6 written) | 9 to 22 | 6 in 4 stories, 7 in 2, 12 and 13 in 2 |
| Scene roles passed (60%) | 2 of 8 | 8 of 8 |
| Main reversal within 100 of the source | 6 of 8 | 7 of 8 |
| Twist endings | 4 of 8 | 2 of 8 |
| Passed the round trip | 0 | 1 (brief 08 run 3) |

- **Marking the breaks fixes the scene splitting.** Scene roles pass in every story, at 67%
  to 83%; the source encoded again matches 67%. One decoded story passes the whole round
  trip for the first time.
- **The ending is now the main failure.** Six stories fail only on the ending; one fails
  on the climax and main reversal.
- **The break lines changed the ending call.** Between the unmarked and marked runs, five of
  the eight stories changed ending code, though the text differed only by the break lines.
  Twists fell from 4 to 2; the judge found 7. Three encodings of the marked stories (below)
  show the call does not vary by chance.

Encoding again with the breaks cost US$0.40. The blueprint trial has cost US$18.17 in all.

### The ending, encoded three times

The round trip's `--seed` option encodes with another seed. The marked version 4 stories
were encoded twice more, with seeds 2610 and 2620; round trips in
`runs/blueprints/roundtrip-repeats-v4-breaks-s2610` and `-s2620`. The source encoded
again was a twist every time.

| Story | Judge | Unmarked | Marked, three seeds |
| --- | --- | --- | --- |
| brief 03 | ironic | against hope | ironic ×3 |
| brief 03 run 2 | twist | twist | ironic ×3 |
| brief 03 run 3 | twist | ironic | against hope ×3 |
| brief 03 run 4 | twist | twist | twist ×3 |
| brief 08 | twist | twist | ironic ×3 |
| brief 08 run 2 | twist | ironic | ironic ×3 |
| brief 08 run 3 | twist | twist | twist ×3 |
| brief 08 run 4 | twist | ironic | ironic ×3 |

- **The ending call is stable for a given text.** All three seeds gave every story the
  same ending code, while scene counts and other details varied. So one encoding is
  enough, and the round-trip results repeat: brief 08 run 3 passed all three times; scene
  roles passed in 23 of the 24 encodings.
- **The encoder and the judge answer different central questions.** In the three stories
  checked (brief 08, brief 03 run 2, brief 08 run 4), the encoder records the late,
  held-back reveal that the judge calls the twist. But it frames the central question
  around the protagonist's mid-story problem, one the protagonist caused (crossed
  speeches, a cleared fax). Measured against that question the ending is ironic. The
  judge frames the question around the late reveal.
- **So the decoded stories carry a second plot line the source lacks.** The source's
  encodings always pick the twist's question. The decoded stories give the protagonist a
  self-made problem that dominates the middle, and the ending code depends on which
  question a reader takes as central. The round trip's ending check fails on that, not
  on noise.

The two extra encodings cost US$0.88. The blueprint trial has cost US$19.05 in all.

### Version 5: the central question

Version 5 of the notes adds one line for a twist ending: the central question is the one
the twist answers, and the story is not built around trouble the protagonist causes by
their own mistake. Config `configs/blueprints/decode-repeats-v5.yaml`, same seed as
version 4; stories in `runs/20261202T103325Z-blueprint-decode-repeats-v5-6d8c1f`. Encoded
with encoder v2 and the scene breaks marked (`runs/blueprints/roundtrip-repeats-v5-breaks`),
and checked by the AI judge beside version 4 (`runs/blueprints/turns-v5`).

| Breaks marked, encoder v2 | Version 4 | Version 5 |
| --- | --- | --- |
| Twist endings, by the judge | 7 of 8 | 4 of 8 |
| Both turns, by the judge | 7 of 8 | 4 of 8 |
| Twist endings, by the encoder | 2 of 8 | 3 of 8 |
| Encoder's ending agrees with the judge | 3 of 8 | 7 of 8 |
| Main reversal within 100 of the source | 7 of 8 | 3 of 8 |
| Encoder's main reversal after 900 | 1 of 8 | 5 of 8 |
| Scene roles passed | 8 of 8 | 2 of 8 |
| Passed the round trip | 1 | 0 |

- **The endings are clearer but fewer are twists.** The encoder and the judge now agree
  on 7 of the 8 endings, against 3 for version 4. But the judge finds only 4 twists,
  against 7.
- **The main reversal moved to the end again.** The judge still finds a mid-story
  reversal in every story, at 604 to 725. The encoder, though, puts the main reversal
  after 900 in five stories, taking the twist as the biggest turn, as it did for version
  3. Scene roles also failed, in six stories.
- **Version 4 stays the default.** Asking for the twist's central question traded one
  failure for another. Version 5 is kept, so its prompts can be reproduced.

Writing the version 5 stories cost US$4.92 over two capped runs, encoding them US$0.42
and the turns check US$0.12. The blueprint trial has cost US$24.51 in all.

### The format study

On 2 December 2026 the format itself was tested: which fields two model families encode
alike, and how much of a blueprint the decoder needs. A 16-line core of *The Interlopers*'
blueprint gave more coherent stories than the full 59 lines, and meaning notes made them
worse. But the cores of four other stories lost to current Story Builder in 8 of 10
pairs. See [blueprint-format.md](blueprint-format.md).
