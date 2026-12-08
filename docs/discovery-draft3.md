# Draft 3 trial on the original 50 discovery stories

The [first pilot](discovery-reliability.md) found that most readings filled
the available slots for turns and payoffs. Readers also disagreed about
scene boundaries and the point at which a twist occurs. This experiment
changes the measurement while keeping the texts, local model, seed and
reasoning settings fixed. It excludes the validation corpus.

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
