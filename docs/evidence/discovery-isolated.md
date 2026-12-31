# Independent scene and payoff trials

Keep the 500 on hold. Carry the original scene wording forward as a candidate.
Test a separate required payoff explanation before combining changes.

All 33 new local readings passed saved receipt and source validation. Each arm
used the same 11 discovery texts with two historical Draft 2 readings, the same
Qwen settings and the Draft 3 schema. Only one prompt section changed per arm.
The baseline reuses those 11 Draft 3 results. No paid inference or validation
authors were used. These familiar texts are development examples.

Scores are mean percentages across stories, Claude / OpenAI, using
`revision_report.metrics`. Payoff timing compares first-half setups on both
sides. Matching locations can describe different events. The references used
the original scene wording and capped lists, so agreement can favour that wording.

| Instructions | Exact breaks | Nearby breaks | Scene roles | Payoff timing | Pairs | Calls at limit / total |
| --- | --- | --- | --- | --- | --- | --- |
| Draft 3 | 68 / 73 | 82 / 78 | 66 / 61 | 36 / 31 | 48 | 6 / 17 |
| Stricter breaks | 54 / 51 | 69 / 64 | 57 / 52 | 41 / 32 | 44 | 7 / 18 |
| Original breaks | 73 / 77 | 79 / 84 | 76 / 70 | 39 / 39 | 52 | 5 / 16 |
| Causal payoff test | 64 / 59 | 70 / 63 | 69 / 57 | 41 / 39 | 44 | 4 / 15 |

The new arms took 3,899, 3,657 and 3,209 active seconds respectively.
The 24,000-token ceiling remains expensive. Changing either instruction
also moved the other measurements. The combined effect needs its own test.

In *Araby* the stricter rule correctly keeps the final realisation in the
bazaar scene but misses entry to the bazaar at paragraph 25 after travel in
24. Original wording gets both decisions right yet starts a scene at every
paragraph from 1 through 7. Check introductory background separately.

I reviewed all 44 payoff labels. None clearly explains the full causal link.
In *The Cask of Amontillado*, paragraphs 65 and 75 support a strong pair,
but “The trowel” leaves the reader to infer how Montresor walls Fortunato in.
In *Araby* the priest's death and the boy revisiting the room look like shared
setting alone. The schema asks for a few words while the prompt requests a
sentence. Keep the label and require a separate explanation. Check both
citations and the consequence against the text, including omitted links.

## Combined trial, Draft 4

Keep the larger run on hold. Draft 4 restores the original scene wording
and requires a separate nonblank explanation for every payoff. Older
definitions remain readable. No study codebook or default batch changed.

Using the same scoring and story order as above, exact breaks scored
69 / 68, nearby breaks 73 / 75, roles 74 / 63 and payoff timing 45 / 40.
The scene-only gains did not carry over. In Araby the model still split
each of the first seven paragraphs. Timing agreement rose against Draft 3
while the number of pairs fell from 48 to 37. This cannot establish recall.

All 11 receipts verified on replay. The run took 3,448 active seconds,
with five repairs and five of 16 calls reaching the output limit. I read
all 37 explanations and spot-checked passages. This was an analyst review,
without independent human ratings.

- The Cask of Amontillado, 65 to 75, now explains how the mason's sign
  becomes the tool used to wall up the niche.
- Miss Brill, 17 to 18, connects skipping the usual cake to the loss of
  her Sunday ritual.
- Correction after rereading the full paragraph in Hands, 5 to 25.
  His hands do become quiet in darkness. Later he lights a lamp and moves
  his fingers rapidly. The explanation overstates how the quiet enables
  eating and rest. The two descriptions are compatible.
- Araby, 24 to 36, treats the remaining coins as proof the boy chose to
  buy nothing. They cannot establish his motive or what he could afford.

Keep the explanation for auditability. Next, hold the scene map fixed
while extracting payoffs separately. Check each claim against both passages,
flag interpretation and contradictions, and count lost links as well as
unsupported additions before testing on unfamiliar discovery stories.

See the [separate extraction and review results](discovery-screen.md).

## Replay

From the repository root with the [local model](../local-llm.md) running and
the pilot sources restored, run this PowerShell loop. Each arm should verify
or save 11 stories. The isolated prompt directories retain schema version 3
and lock their own text. The production prompt is unchanged.

```powershell
foreach ($arm in 'scene','original','payoff','combined') {
  uv run nde blueprints draft-define "configs/local/trial-$arm.yaml" --batch-seconds 21600
  if ($LASTEXITCODE) { throw "Failed $arm" }
}
```

For the combined trial alone run
`uv run nde blueprints draft-define configs/local/trial-combined.yaml --batch-seconds 21600`.
Inspect the saved Cask definition under
`runs/blueprints/discovery/trial-combined/cask-of-amontillado`. Each payoff
should include a label, two ordered citations and a separate explanation.
