# Draft 3 trial on the original 50 discovery stories

The [first pilot](discovery-reliability.md) found that most readings filled
the available slots for turns and payoffs. Readers also disagreed about
scene boundaries and the point at which a twist occurs. This experiment
changes the measurement while keeping the texts, local model, seed and
reasoning settings fixed. It excludes the validation corpus.

## Decision after the trial

**Keep the uncapped lists and the two disclosure citations. Hold the larger
run.** Draft 3 removed the four-item pile-up, but scene and payoff agreement
fell against both independent readings. Test those changes separately before
choosing a format for the remaining stories. The [paired evidence](evidence/discovery-draft3.md)
includes every story and the comparison denominators.

All 50 saved definitions passed receipt and citation validation. The batch
took 4 h 35 min of active attempts, up from 2 h 36 min. Of 76 local calls,
24 reached the 24,000-token ceiling. Twenty-two stories needed a total of
26 repairs, compared with four stories and four repairs before. No paid
inference ran. At this speed another 450 similar stories would take about
41 hours. A saved result can still omit events or misread a passage.

| Question | Finding | Consequence |
| --- | --- | --- |
| Did the cap matter? | 46 stories now have more than four turns and 31 have more than four payoffs. The medians are seven and five. | Keep variable-length lists. Check for over-selection before treating counts as properties of the stories. |
| Are the two disclosure moments useful? | Inference precedes confirmation in 32 stories. Six share a paragraph and 12 cite neither. None gives inference alone. Only 26 of the 38 paired cases also mark a late reveal. | Keep both citations. Check whether the model forces certainty or mistakes ordinary anticipation for a twist. |
| Did scene segmentation improve? | Exact boundary agreement fell from 79% to 68% against Claude and 83% to 73% against OpenAI. | Try the original scene instructions with the other changes held fixed. |
| Did payoff selection improve? | 199 of 269 pairs start in the first half. Restricting both versions and the references to that window, location agreement fell from 57% to 36% and 60% to 31%. | Audit whether each claimed payoff actually explains a consequence. Separate first mention from first consequential use. |
| What held up? | Ending outcome agreement stayed at 91% against both. Main-turn location stayed at 82% against Claude and rose from 73% to 91% against OpenAI. | Retain these for broad comparisons. Two additional matches on 11 stories are weak evidence of improvement. |

### Source checks

These are analyst observations on the pinned texts. No human ratings were
collected. Several instructions changed together. Disagreement with previous
readers alone cannot identify which reading is right.

- In *The Open Window*, Draft 3 marks a contradiction in paragraph 18 and
  the approaching figures in 24. The figures also fit Framton's fear of ghosts.
  Ordinary conversation in 26 gives stronger evidence that the men are alive.
  The split exposes a useful distinction even when the second citation is debatable.
- In *The Cask of Amontillado*, the cited inference is the opening declaration
  of revenge. The explanation calls it explicit and also appeals to paragraph
  2. A stated intention followed by its execution need not be a hidden truth.
- In *Araby*, the count fell from 14 scenes to 10. Draft 3 still starts a
  scene at the final realisation in paragraph 37 although the preceding
  action already takes place in the bazaar. The new instruction alone did
  not eliminate splits based on narrative function.
- In *The Well*, the revised pairs include the bracelet dropped in paragraph
  92 and the retrieval attempt in 116. Another pair links the candle test in
  130 to the falling candlestick in 140. The latter citation needs a clearer
  explanation of what the earlier test makes happen.

For the next small comparison, vary one instruction at a time on discovery
stories. Check exact scene breaks, evidence for each payoff and the frequency
of token exhaustion. Include examples where no twist is justified. Use the
existing saved readings for continuity and inspect disagreements in context.
No change to the released codebook or wider run follows automatically.

## What changed

- Turns and payoffs can be empty or have any length. A nonempty turn list
  has one main turn. The reveal instructions no longer suggest a count.
  Output tokens are still finite. A missing event can reflect selection.
- Scenes follow the time and place of the action. The prompt distinguishes
  a cut to an enacted flashback from someone's recollection in conversation.
  A change in function alone cannot start a scene.
- For the central twist, `inference_paragraph` records the earliest supported
  inference and `confirmation_paragraph` the first point that settles it.
  Each needs textual evidence. They can coincide, including with the main
  turn. An unresolved inference can have no confirmation. Both can be absent.
  This measures textual support, not a particular reader's reaction.
  The separate late-reveal flag retains the last-fifth question.
- A payoff links an identifiable detail to its first consequential use in
  a later paragraph. Same-paragraph links are outside this measurement.
  Search the whole story for the earliest setup. Derive the first-half
  subset from word position for comparison. A late setup remains visible.

The experimental change leaves Draft 1, Draft 2 and SBF1 readable. Never
populate both new citations from the old twist mark. Mixed-version agreement
omits that comparison. Within Draft 3, agreement on two missing citations
counts as a match, so always inspect presence too.

## Run or resume

Use PowerShell 7 in the repository root. Install the pinned uv and start
[local Qwen 4](local-llm.md) with Jinja and 65,536 tokens. The first run
needs network access for any missing Gutenberg sources.

```powershell
uv run nde patterns prepare-discovery --draft-version 3 --report .nde/discovery/draft3.json && uv run nde blueprints draft-define configs/local/discovery-v3.yaml --batch-seconds 43200
```

Expect 50 accepted sources. The batch checks saved receipts and encodes
pending stories under `runs/blueprints/discovery/draft3`. Use only one writer.
For a short manual check append `--max-new 1 --out runs/blueprints/draft3-smoke`.
Run that twice. The second invocation should verify the first story and
attempt the next. Inspect the saved definition for the two citation fields.

## Compare

With the original pilot, completed Draft 3 batch and saved Draft 2 Claude
and OpenAI comparison sets restored locally, run from the same directory

```powershell
uv run python -m nde.blueprints.revision_report
```

Expect `runs/blueprints/discovery/draft3-evidence.md`. This offline check
verifies both local batches and requires the same 50 stories and the same
11 comparison texts. The historical references used different instructions.
They can test continuity on shared measures. They cannot validate the new
inference and confirmation distinction or establish the true event count.
