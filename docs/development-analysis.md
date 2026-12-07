# Reading the development comparison

For existing dense runs follow the [historical replay instructions](local-llm.md) before resuming. Use fresh output paths for Qwen 4.

See the [completed development findings](brief-development-findings.md)
for coverage, failures and the replication decision.

## Run or resume from the repository root

Use the pinned uv and [local KoboldCpp setup](local-llm.md) with the
specified Qwen model on IPv4 loopback port 5001 and 65,536 tokens of
context. Allow several days on a single server. The optional fetch flag
retrieves missing public-domain originals and verifies their manifest
hashes. Omit it when the four volumes are cached. All inference stays
on loopback, with no hosted fallback.

```powershell
uv run python -m nde.blueprints.development_report runs/development135 --run --fetch-source
```

Expect 72 planned proposals and 72 planned pairs in development.json.
Full coverage takes 648 calls. Missing evidence gives a nonzero exit
after reporting. Inspect the underlying failure records. To check resume,
repeat the command after it exits. Completed calls and failed attempts
should retain their original timestamps and token totals. Omit both flags
for offline reporting. Use one writer per directory. Keep the entire
ignored run directory for replay and use a new directory for new draws.

The runner snapshots the design, seeds and cores. It retains failed and
interrupted calls, including unknown usage, and never resends them.
An interrupted multi-call comparison reuses matching valid responses,
keeps the original presentation key and attempts outstanding orders.
A transport outage stops the development command. Restore the same local
server and resume. Keep the checkout, paths and saved inputs unchanged.

## Design

The [frozen design](../examples/brief-pilot/development.json) follows
the [owner decision](brief-repeat-findings.md). Garden and orbit repeat
pilot material. Harbour, hotel, market and radio add four new creative
prompts. All four saved cores have prior project exposure. Cask and
Tell-Tale also appeared in both pilots. This is development, with no
registered pass rule. No re-encoding or changes to benchmark inputs.

Each cell gets a new independent seed-only draw without a core, a direct
draw and a simplified backwards draw. One generation each, temperature
0.8, 6,000 output tokens, no retries or repairs. All request schema-constrained
JSON. Guided schemas enumerate every required marker. Validate the actual
response and retain failures even if the server ignores constraints.
Private mapping and planning notes consume some of the same allowance.

Each cell uses one prespecified alternative structure for all three draws.
Rotate through the three alternatives twice across six seeds. Judge fit
in both orders, inspect resemblance to the cell original and audit character
knowledge independently. Compare each readable pair in both orders for
creative preference and separately for causal coherence. All judges use
xhigh and the same model as generation. There is no assumed leading method.

Optional blind reading uses the [owner commands](pilot-owner.md) with
this run directory. Development exports every readable pair. Show just
one packet at a time before disclosure. Accept tie for no meaningful
difference, unknown for uncertainty and A or B with optional
`--strength slight` or `--strength clear`. Reasons are optional.
Never infer a strength that the reader did not give.

## Report files

Start with `development.json` in the run directory. Keep `report.json` and
the underlying calls for audit. The older pilot summary records preference
direction only. It groups slight and clear wins together. The development
report keeps them separate.

## How large was the preference?

Read `contrasts` one method pair at a time. Each seed and assigned core
contributes one planned pair. The creative judge sees both orders. Labels
are restored to method names before comparing votes.

| Outcome | Interpretation |
| --- | --- |
| clear | Same winner and a clear preference both times |
| slight | Same winner and a slight preference both times |
| mixed | Same winner, different strengths |
| tie | No meaningful difference both times |
| disagreement | Different winners, or a tie in just one order |
| missing | A draw or a valid order is unavailable |

Only clear wins count toward the descriptive margin. For each seed,
`net_clear` is the first method's clear wins minus the second method's
clear wins, divided by all pairs with two valid votes for that seed.
For example, two clear wins for direct, one slight win for seed and
one missing pair yield −2/3 for seed-direct. A negative value favours
the second method. A zero can hide balanced wins or many inconclusive
comparisons. Read the counts alongside the margin.

The mean `equal_seed_net_clear` gives each represented creative seed the
same weight even when coverage differs. A seed with no usable pairs has
a null margin and is omitted from this mean. Check `seeds_with_votes`
and the per-seed counts for selective losses. Compare the overall result
with `by_core` and each `without_core` recalculation. Check whether the
sign or size depends on one core and whether dropping it removes an
entire seed. Repeated draws share creative material. Comparisons also
reuse proposals. These six development seeds and same-model judgements
cannot establish human preference or transfer to unseen material.
There is no pass threshold.

## What else changed?

- `pairs` keeps both creative preference and the independent coherence
  result. `pair_sides` counts each pair once per participant, so its seed
  and core totals count each pair twice.
- `draws` and `proposals` cover all planned attempts. Compare absolute
  `cell_fit` and `alternative_fit` in forward/reverse order alongside
  the relative choice. A better match can still be poor. For seed-only
  controls the cell core is just a reference.
- `knowledge` lists the distinct trace verdicts. Inspect the underlying
  evidence for what each character could know. `copying` gives the highest
  resemblance concern and notes uncertainty in any dimension. `source`
  names flagged dimensions. A flag needs inspection.
- `usage` groups measured calls, retries, known tokens, summed call seconds,
  failures or pending calls, and provider cost independently by seed, core
  and method. Compare totals within one grouping. A pair call counts fully
  for its seed and core. Each participating method receives half of its
  usage, so fractional method counts are expected. Check `unknown_usage`
  before treating reported token counts as complete. The overall request
  totals and invalid or pending paths are in `report.json`. A valid response
  can still fail a later mapping check. Inspect generation failures too.
