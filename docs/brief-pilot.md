# Twelve planning briefs

For existing dense runs follow the [historical replay instructions](local-llm.md) before resuming. Use fresh output paths for Qwen 4.

For the approved expansion to 72 briefs, see the
[development comparison](development-analysis.md).

This exploratory pilot is the owner checkpoint for #134. Keep its report
private until the blind [owner review](pilot-owner.md) is recorded.

## Run from the repository root

Use the pinned uv and [local Qwen server](local-llm.md) on 127.0.0.1 port
5001 with 65,536 tokens of context. Allow several hours. The optional
source fetch downloads missing public-domain volumes and checks their
manifest hashes. Omit it if both originals are already cached.

```powershell
uv run python -m nde.blueprints.pilot_report runs/pilot134 --run --fetch-source
```

Expect a private report.json and a directory per seed and core. A fully
successful run has 12 proposals, 12 pair comparisons and 108 local calls.
Check that each seed-only input has a different draw and no core. Compare
the forward and reverse packets. The stories should swap positions and the
report should restore the method labels before counting agreement.

Use a fresh output directory for an independent replay. Use only one writer
per directory. Repeating the command skips existing attempt directories,
including failed or interrupted ones. A missing result stays missing and
causes a nonzero exit. Inspect failure.json and the individual request logs.
Omit both flags to rebuild just the report offline. Keep the entire output
directory for replay. Git ignores it. Sampling and the random creative
presentation order can differ on replay. The saved requests and private
keys preserve the actual orders.

## Frozen comparison

The [design](../examples/brief-pilot/design.json) fixes two new open prompts,
two previously exercised Poe cores and the draw allocation before generation.
The earlier ferry examples are excluded. The two cores contrast successful
concealment with confession but share an author. Neither is a holdout.

Each cell gets a fresh seed-only control, direct construction and backwards
construction. All use the same generation allowance and no repairs. The
extra planning notes consume part of that allowance. Every judge uses the
same local model at xhigh. No hosted fallback or registered gate is involved.

- Compare every pair for reading preference using the briefs alone with
  their seed. Separately compare causal coherence with outlines. Reverse
  both comparisons. A stable tie, an order disagreement and a missing vote
  have different meanings.
- Compare each proposal against both anonymous cores in both orders.
  For controls the cell core is only a reference. Audit character knowledge
  once per proposal independently of the pair votes.
- Screen each proposal, including the control, against the cell original.
  A flagged dimension warrants inspection. It does not prove copying.

Read the individual rows before the marginal counts. Pair sides count
each comparison twice, once per participant. There are only four matched
cells and two independent seed prompts. Repeated comparisons share stories.
A pooled win rate would overstate the evidence. Inspect reversals across
seeds and cores, missing draws and order sensitivity. The generator also
judges its own work. The deliberately balanced human sample cannot estimate
population agreement.

Expansion requires the owner's recorded decision after review and diagnosis.
The [4 December findings](brief-pilot-findings.md) reveal methods and votes.
Replication depends on a promising development method. Full story writing
depends on validation. Keep benchmark inputs, registered results and defaults
unchanged throughout the pilot.

## Revised repeat

The [repeat findings and expansion decision](brief-repeat-findings.md) reveal
the blind comparisons.

With the same prerequisites, run this from the repository root.

```powershell
uv run python -m nde.blueprints.pilot_report runs/pilot134-repeat --run --repeat --fetch-source
```

The [repeat design](../examples/brief-pilot/repeat.json) keeps both seeds,
both cores and the original budgets. Draws 13421–13432 are fresh. Expect
the same maximum of 108 calls. Keep the two output roots separate. A
different design in an existing root causes an error before generation.

Only this version lowercases generated ending labels before validation,
retaining raw answers and logging spelling changes. Unknown labels still
fail. Direct construction keeps its prompt. Backwards planning asks for an
ending, a necessary cause and a source of knowledge. The creative judge
records plausibility and unnecessary complexity separately in each order.
Knowledge traces prioritise each actor's most consequential decision, so
secondary gaps may be missed. Other screens retain their original prompts.

Follow the [owner review](pilot-owner.md) using the repeat directory. Show
each numbered packet verbatim. Check it against the matching forward or
reverse creative request. Only the judge instructions and response schema
should be additional. Record the owner's words before disclosure. Changes
in both draws and prompts prevent attributing any difference to a single
revision. This is still development material.
