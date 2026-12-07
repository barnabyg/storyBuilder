# Does a borrowed core fit the brief?

**Keep ordinary Story Builder as the default.** On three briefs, matching
by aftermath beat always using Tell-Tale, lost to always using Cask and
left the score against ordinary unchanged. The only switch away from
Cask lost. This small AI screen cannot settle matching more generally.

Development pilot for [#126](https://github.com/barnabyg/storyBuilder/issues/126).
Rule fixed on 4 December before the direct comparison. The earlier
[Story Builder comparisons](blueprint-format.md) were already known.
This is exploratory, with no pass rule or change to registered results.

## Selection from the brief alone

Match the space needed **after** the decisive action. If the ending requires
showing a settled consequence, choose *Cask* (climax at 83.3%, then resolution
and a distant coda). If it explicitly cuts off at a confrontation with the
consequence pending, choose *Tell-Tale* (climax at 99%, no aftermath).
Abstain if neither or both apply. Ignore genre, names and source ending mood.
Use the saved OpenAI SBF1 cores, including their original turns. This tests
one timing distinction, without assuming that a main turn is the climax.

| Dev brief | Pick | What needs space |
| --- | --- | --- |
| 01 | Cask | After the boat loss, establish trust and Ada's self-respect. |
| 04 | Cask | Show the route change and what public credit does for Nell. |
| 07 | Tell-Tale | Stop as the guild arrives. Leave the penalty unresolved. |

Use only the complete rectangle of saved corpus decodes. Freeze both fixed
policies (always Cask, always Tell-Tale). Compare the pick directly with the
other story using blind local xhigh coherence in both orders. Require the same
winner twice, otherwise tie. Report missing orders separately. Against each
fixed policy count identical selections separately with zero gain. Divide
wins minus losses by all three briefs for net gain. Also compare with uniform
choice (mean of the two fixed-policy gains). Separately look up each policy's
direct comparison with ordinary Story Builder in the saved two-order Claude
results. Never infer a preference transitively across pairs or pool judges.

## Coverage and controls

The rule selects on 3/3 eligible briefs, covering 3/10 development briefs.
The four corpus cores have 10/12 planned decodes. Open Window and Désirée
lack 07 after the spending stop. Interlopers has different briefs (03, 08)
and informed decoder tuning. Exclude all three before selection. This
restricts the question to two Poe structures. Both are first person, with
an unchanged protagonist. Timing, ending type and other differences travel
together, so a win cannot isolate timing as the mechanism.

All nine stories use the same writer (`gpt-6.1-sol`), seed 2100, one draw
and a 2,000-word target (actual 1,995–2,037). Both borrowed arms use
[notes v4](../configs/blueprints/format/decode-corpus-cores.yaml).
The ordinary arm is `continuity` from
`runs/20261129T224034Z-layered-gate-dev-v1-e9dc7c`.
The selector reads the requested ending. The [decoder](../src/nde/blueprints/decode.py)
then substitutes the core ending throughout writing and repair. Ordinary
Story Builder keeps the requested ending. The fixed comparisons isolate
selection within that decoder. The ordinary comparison measures the whole
pipeline, including this difference in instructions.

## Direct test of selection

Local Qwen3.8-27B Q4_K_M, xhigh, `judge_coherence@1`, run
`20261204T113603Z-matching-dev-126-ed2950`. Each cell gives the preferred
story and recorded strength after restoring the labels.

| Brief (pair) | Cask shown first | Tell-Tale shown first | Pick versus other |
| --- | --- | --- | --- |
| 01 (2) | Cask 2 | Cask 2 | win |
| 04 (1) | Cask 1 | Cask 1 | win |
| 07 (3) | Cask 2 | Cask 2 | loss |

| Matched versus | Wins | Losses | Judged ties | Identical | Net per brief |
| --- | --- | --- | --- | --- | --- |
| Always Cask | 0 | 1 | 0 | 2 | −1/3 |
| Always Tell-Tale | 2 | 0 | 0 | 1 | +2/3 |

Uniform choice gives an expected matching advantage of +1/6. That can
come entirely from choosing the stronger core more often. A random
permutation preserving two Cask picks and one Tell-Tale has exactly the
same expected score as matching here. There is no evidence of a benefit
from assigning those picks to these particular briefs.

Both orders on 04 needed repair after reaching 24,000 output tokens.
All six orders returned valid decisions. Dropping 04 still leaves the
loss against fixed Cask and one win against fixed Tell-Tale.

## Against ordinary Story Builder

Saved Claude Fable 5.2 judgements, in both orders, from batches
`blueprint-core-cask-of-amontillado` and `blueprint-core-tell-tale-heart`.
Both cores lose on 01 and 04 and win on 07. **Every policy scores one win
and two losses.** Even picking with hindsight cannot improve that score
from these two candidates. These are AI coherence preferences.

## Independent checks

**Boundaries and roles.** Compare the two paid SBF1 readings under
`runs/blueprints/format/sbf1-{openai,claude}/<source>/definition.json`.
Paragraph numbers below are one-based. Count common starts excluding the
compulsory first paragraph. Compare the assigned function at those starts.

| Source | OpenAI / Claude scenes | Common later starts | Same function | Main turn / climax agreed by both |
| --- | --- | --- | --- | --- |
| Cask | 10 / 6 | 4, 24, 68, 75, 89 | 4/5 | 71 / 77 |
| Tell-Tale | 9 / 5 | 3, 4, 12, 14 | 1/4 | 16 / 18 |

Claude calls Cask's last scene resolution and OpenAI calls it coda.
For Tell-Tale even the scene labelled climax moves (4 versus 18), although
both pinpoint the decisive paragraph at 18. The point ordering survives
this check. Exact scene instructions are much less secure.

**Character knowledge.** Separate AI spot check of a consequential fact
in each final story (`r1/story.md`). Trace access before use, independently
of the coherence vote. No definite leak in these nine checks. This leaves
other facts unchecked.

| Brief | Cask | Tell-Tale | Ordinary |
| --- | --- | --- | --- |
| 01 | Martin asks Ada to corroborate a fault and describes leaving the boat loose near the rocks. | Ada hears the pump and shoal plan second-hand from someone Martin told. | Martin describes the false accidental grounding to Ada. |
| 04 | Reed reads the hold aloud before Nell asks about signature. | Samuel reads the figures before Nell directs attention to the paired pages. | Arthur reads the report and Nell asks about her written name before pointing it out later. |
| 07 | Ilse checks the ledger and reads settlement terms before using them. | Quill examines the voucher and ledger before refusing relief. | The reserve notice and named withdrawal record explain how officers identify Ilse. |

**Ending failures.** All three selections miss a requested consequence.
Cask's boat survives. Nell stops unsafe work but gets no visible career
credit. Tell-Tale ends sharply, yet Ilse collects the last year and Hesta
dies. Even the coherence win over ordinary on 07 misses the third way.
Keep compliance separate from the blind vote.

## Costs and next comparison

No new paid calls. Local judging took 95 minutes and eight calls including
repairs (47,252 input and 102,680 output tokens, zero cache hits, US$0).
At the saved writer rates ($2/M input and $10/M output),
the nine reused stories represent about $4.10 in historical generation
($1.61 Cask, $1.30 Tell-Tale, $1.19 ordinary, rounded independently from
the per-story token budgets). The matched three account for $1.33 of that
total. This excludes earlier encoding and judging, reported for the wider
[format study](blueprint-format.md#cost-and-commands).

For a fresh development comparison, first require compatible ending
obligations (including who survives and what remains unresolved). Record
no match when none qualifies. Rank qualifying cores by the same aftermath
rule, breaking ties by source ID. Freeze choices and reasons before writing.
Use untouched development briefs, the same writer and paired seeds in all
arms, and give every arm the same explicit ending obligations. Include a
fixed core and a shuffle of the picks across briefs to hold source frequency
constant. Report coverage and fallback to ordinary on abstentions separately.
Judge every contrast directly in both orders with the same independent
panel. Keep splits, failures, knowledge checks and ending compliance visible.
Summarise by brief across seeds. This needs new writing and remains unrun.

## Replay

Requires the two original ignored run directories below and the
[local xhigh server](local-llm.md) on loopback. From the repository root
with the project environment active, prepare a fresh batch once.

```powershell
nde eval batch matching-dev-126 --seed 2402 --from runs/20261202T172943Z-blueprint-core-corpus-cask-of-amontillado-0839ed cask-of-amontillado --from runs/20261202T172943Z-blueprint-core-corpus-tell-tale-heart-cc22dd tell-tale-heart
```

With that batch present, the launch command is

```powershell
nde run configs/local-dense/matching-dev.yaml
```

Expect three anonymous pairs presented twice each. Inspect
`nde review compare matching-dev-126` against the direct results above.
Reuse the saved ordinary reports separately. A clean clone lacks the
private run and batch files. Do not regenerate them with paid calls.
