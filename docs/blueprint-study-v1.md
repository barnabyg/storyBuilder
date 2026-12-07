# Published-story blueprint study, specification v1

[Issue 146](https://github.com/barnabyg/storyBuilder/issues/146) freezes the
measurement for the 50-story discovery pilot. Use **Draft 2 unchanged**.
It separates a late disclosure from a protagonist's realisation and preserves
comparability with the independent readings in the [format study](blueprint-format.md).
Changing the question or event definitions now would lose that comparison.

This is an experimental analysis specification. SBF1 remains the released
codebook. Adoption of SBF2 would need a separate owner decision.

## Frozen inputs

The reproducible baseline is revision
`f65a938eebe2d9d5af4ae50e5737ac20323f60e9`.

- Use the [Draft 2 schema and comparison rules](../src/nde/blueprints/draft.py)
  and the checksum-locked [blueprint_draft v2 prompt](../prompts/blueprint_draft/v2.yaml).
  The encoder supplies the schema, title, author and numbered paragraphs.
- Use the [local xhigh profile](../configs/local/draft2-xhigh.yaml) for inference.
  Run Qwen 4 35B-A3B UD-IQ4_XS through KoboldCpp with Jinja enabled, the
  embedded chat template, default global thinking and 65,536 context tokens.
  See the [local smoke check](local-llm.md#run-a-smoke-test). Verify that any
  endpoint override still points to this local model.
- Use seed 2600, temperature 0, thinking enabled, xhigh in both effort fields,
  at most 24,000 generated tokens per call (subject to remaining context),
  at most two repairs and a zero-dollar budget. Record actual server build,
  model identity, configuration, prompt checksum and source revision with runs.
- The profile names the historical 11-story benchmark. For the pilot, copy
  it and set the discovery manifest, source directory and a fresh output
  directory. Resolve paths relative to that copy. Run `nde blueprints draft-define`
  with the copied config. Keep deliberate repeat runs identifiable and avoid
  reusing cached answers when measuring repeatability.
- Preserve original source checksums, paragraph boundaries, definitions and
  call records. Keep the validation authors separate until the analysis
  protocol is frozen. Version changes to measurement or inference, use fresh
  outputs and repeat affected pilot checks before combining results.

## What can be measured

The saved definition contains paragraph citations and short textual evidence.
Retain it for audit. Use structural fields for pattern discovery. Exclude names,
summaries and story wording from similarity measures. Join genre, publication
date, translation and author from corpus metadata where available.

| Question | Recorded evidence | Derivation and limits |
| --- | --- | --- |
| How is space divided? | Ordered scene starts and one function per scene (setup, inciting, rising, turn, climax, resolution) | Count scenes and measure lengths to the next start or end. Use the first inciting scene start as a proxy only. The exact inciting event has no separate citation. |
| How does pressure change? | Tension at each scene's start and end, ordinal 0 calm through 4 extreme | Compare directions and peak bands. Interior peaks and elapsed fictional time are unknown. |
| When does the central problem arise and resolve? | Holder, question, first matching kind in priority order (danger, truth, relationship, choice, goal), opposition (person, nature, society, self, fate), raised and answered paragraphs | Measure duration only for answered questions. For open questions the final paragraph is a placeholder. Exclude it from answer timing even though the historical agreement report compares it. |
| How do fortunes change? | One to four selected turns, each with kind (fortune, relationship, knowledge, decision), better/worse direction, ordinal size 1–3 and summary. Exactly one is main. | Sort by source paragraph for spacing and sequences. Four is a cap. A main turn is compulsory, so its presence cannot be a discovery. |
| Where is the decisive event? | Climax paragraph, main turn and optional twist have distinct meanings | Compare spacing. Main turn and climax may coincide. Main turn and twist cannot share a paragraph by construction. Report the post-climax share separately from the share labelled resolution. |
| Who enters and learns? | First appearance and role of acting or speaking characters (protagonist, antagonist, ally, other). Each key reveal has a fact, learner, paragraph and withheld flag. | Measure entry timing by role and disclosure timing by learner. Resolve names only within a story. Unmatched learners stay unknown. These selected reveals cannot reconstruct everyone's knowledge. |
| How far ahead are details planted? | Paired plant and payoff citations with a concrete detail | Subtract plant position from payoff. The prompt selects up to four important details planted in the first half. Early planting and a short list follow from selection. No payoff type is recorded. |
| Which endings occur together with other features? | Answered, outcome (wanted, not_wanted, mixed, unclear), late reveal, realisation, self-caused outcome and defeated intent | Retain each separately. Late reveal means a withheld fact in the last fifth recasts earlier events. Realisation may coexist. The summary ending code loses information. |
| Does perspective or character change matter? | Viewpoint (first person, close third, distant third, shifting) and a protagonist change flag | Compare groups. A change in belief, attitude or self-image differs from a change in circumstances. Its precise timing is unknown. |

The [Qwen comparison](qwen4-local.md#blueprints) supports provisional
segmentation. Review roles, turns and endings separately. The pilot determines
which fields support primary analysis, broad comparisons or neither. Check
stability across authors and story lengths. Similarity and frequency alone
cannot show that a structure improves a story.

## Positions, missing values and agreement

Number cleaned paragraphs from **1**. Count whitespace-separated words.
For paragraph *p*, divide words strictly before *p* by total words, multiply
by 1,000 and use Python `round` (nearest, ties to even). Positions run from
0 to the end boundary 1,000. Keep paragraph indices and raw word counts for
exact lengths and ordering. Equal rounded positions can hide distinct events.
Events in one paragraph have unknown relative order. The paragraph start is
only a proxy for the event's location.

A null twist means none recorded. Empty lists count as zero selected items in
a valid reading. A missing or invalid reading contributes no zeros. Report
denominators, exclusions and ambiguous cases. Keep explicit `unclear` outcomes.
Flag inconsistent evidence (such as reversed payoff order, an answer before
its question or disagreement between twist presence and late reveal) for
review. Leave the affected measure unknown pending review. Preserve the raw
answer. The schema requires several judgements even where evidence is weak.

For two readings of the **same cleaned text**, reproduce `nde blueprints agree`.

- Match internal scene boundaries within **±50** thousandths. Other compared
  points use **±100**, inclusive, including both ends of a payoff pair.
  These are comparison tolerances, with no implication of source precision.
- For lists, greedily take the first eligible unused counterpart in supplied
  order. Average the matched fractions in both directions. Two empty lists
  agree, one empty list disagrees. Timing matches alone do not establish that
  two analysts identified the same fact or turn.
- Compare scene functions at each scene midpoint against the other reading
  and average both directions. Compare categorical values exactly. Two absent
  twists agree. Report presence alongside timing to expose agreement from absence.
- Average over shared stories and report coverage. The comparison projection
  omits fields including tension, character entries and question onset.
  Assess these separately before relying on them.

Use the original readers for SBF1 and Draft 1. For cross-format comparison,
restrict interpretation to shared measures. The SBF1 projection folds nine
roles into six and uses the main reversal as a proxy. Draft 1's late recast
cannot distinguish both Draft 2 answers. Keep the two drafts in separate
agreement reports because the reporter expects matching ending keys.
The comparison code `EE` denotes
epiphany and does not extend SBF1. Never rewrite historical files.

## Worked example and offline check

[The mill](../examples/blueprint-study-v1.yaml) contains four original
paragraphs and one hand annotation in YAML for readability. The definition
mapping corresponds to the JSON response. It illustrates the calculation
without claiming model agreement or adding a story to the corpus.

Nell pockets a hairpin, becomes trapped by a flood, picks the lock and reaches
safety. The paragraphs contain 9, 11, 10 and 10 words. Scene starts are
therefore **0, 225, 500, 750**. The hairpin pays off at 500, coinciding with
the main turn and climax. The escape question opens at 225 and is settled
at 750. The last quarter is resolution. The ending is wanted with no twist.

From the repository root with the project's pinned uv, run the offline check.

```powershell
uv run --locked pytest -q tests/test_blueprint_study_spec.py tests/test_blueprint_draft.py tests/test_blueprints.py
```

Expect passing checks for the profile, prompt rendering, example citations
and positions, Draft 1/2 separation and SBF1 round trips. No live inference,
downloaded stories or manual application check is required.
