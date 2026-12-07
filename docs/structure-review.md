# Does the outline earn the proposed structure?

For existing dense runs follow the [historical replay instructions](local-llm.md) before resuming. Use fresh output paths for Qwen 4.

Choose two distinct saved cores before reading judge results. For a guided
draw, include its assigned core and a plausible alternative. For a seed-only
draw, use the same two candidates as a control. Keep candidate selection
fixed across comparisons. This screen measures structural fit and causal
support. It cannot tell you which story a reader would choose.

## Try it

Start [local KoboldCpp with Qwen](local-llm.md) on IPv4 loopback port 5001
with a 65,536-token context. Use the project's pinned uv. From the repository
root run this PowerShell command. It generates fresh examples and screens
the guided draw, a damaged copy and a seed-only control. Allow time for nine
xhigh calls in addition to generation.

```powershell
& {
    $root = "runs/structure-" + [guid]::NewGuid().ToString("N")
    $first = "data/blueprints/core/tell-tale-heart.sbf"
    $second = "data/blueprints/core/cask-of-amontillado.sbf"
    $guided = uv run python -m nde.blueprints.construct examples/creative-seed.json $root --core $second
    if ($LASTEXITCODE) { throw "Guided generation failed in $root" }
    $seed = uv run python -m nde.blueprints.construct examples/creative-seed.json $root
    if ($LASTEXITCODE) { throw "Seed generation failed in $root" }
    uv run python -m nde.blueprints.structure_review "$root/$guided" $first $second "$root/intact"
    if ($LASTEXITCODE) { throw "Inspect $root/intact" }
    uv run python -m nde.blueprints.structure_review "$root/$guided" $first $second "$root/broken" --omit-event 3
    if ($LASTEXITCODE) { throw "Inspect $root/broken" }
    uv run python -m nde.blueprints.structure_review "$root/$seed" $first $second "$root/baseline"
    if ($LASTEXITCODE) { throw "Inspect $root/baseline" }
}
```

For an existing [draw](brief-construction.md), run just the review line with
its directory, both core paths and a fresh output directory. The optional
`--omit-event N` removes one event from an in-memory copy and renumbers later
events. Numbering starts at 1. Inspect the original outline first when
designing a new challenge. Regeneration can vary, so removing event 3 may
break a different link or leave the story coherent.

## Reading a review

- Keep the output directory private. Before judging, `design.json` records
  the exact story, both decoded structures, their paths, the assignment
  recovered from the saved draw and any omission. A duplicate structure or
  absent assigned core stops the run. A control has a null assignment.
- Two fresh requests show the same anonymous brief and outline. Each asks
  for an assessment of A and B separately, then a comparison. The second
  request swaps the structures. Neither includes paths, assignment, method,
  claimed mapping, construction notes or earlier scores. Content itself can
  suggest a familiar structure.
- Read `result.json` for each order's labels, fit, cited events, missing
  evidence and forced coincidences. A winner requires agreement after
  restoring labels. Guided winners are `assigned` or `alternative`. Controls
  report `first` or `second` in command order. Two ties give `tie`. If
  either judgement lacks evidence, expect `insufficient`. Other mismatches
  give `disagreement`. A failed order gives `failed` and preserves any
  surviving assessment.
- A separate request sees only the story. Check each actor's required fact
  and earlier source or gap in `knowledge.traces`. A missing knowledge audit
  leaves the structural result intact. Any failed call is listed in
  `failures` and makes the command exit unsuccessfully.
- Each versioned call file records the exact prompt and schema, local model
  settings, seed, final answer, usage, elapsed seconds, zero provider cost,
  retries (none) and errors. Transport failures can leave usage unknown.
  Elapsed time includes queueing. All judging uses local xhigh at temperature
  zero and seed 2400. No hosted fallback is configured.

Qwen judges its own generated material. Review citations, omissions and
inferences independently. The schema checks response fields, without
establishing that citations are accurate or that all actors were covered.
Exact scene timing is particularly hard to infer from a short outline.

## Ferry development check

On 4 December 2026 we reused the saved direct Cask and seed-only ferry draws
from the construction pilot. We fixed Tell-Tale first and Cask second for all
three reviews. Both cores use first person and an unchanged protagonist.
Cask leaves room after its hoped-for climax, whereas Tell-Tale ends near an
ironic climax. These features vary together. The guided outline offers a
plausible partial match because the rescue follows Elias's decision, although
it lacks the later coda. In the damaged copy we removed the locker discovery
at event 3. Elias now confronts the captain about a log he has never seen.
This is an exploratory check with no pass rule.

| Outline | Tell-Tale shown first | Cask shown first | Combined fit |
| --- | --- | --- | --- |
| Direct Cask | Cask | Cask | Assigned |
| Same draw with event 3 removed | Cask | Cask | Assigned |
| Seed only | Tell-Tale | Cask | Disagreement, no assignment |

In both orders and both guided versions Qwen judged Cask a partial fit and
Tell-Tale poor. The hoped-for rescue and space for resolution helped Cask.
The missing late coda and scene count mismatch weaken that reading. On the
control it chose the first candidate each time, interpreting the firing as
an ironic reversal in one order and emphasising the successful rescue in
the other.

The separate audit caught the planted gap despite the unchanged fit. It
marked Elias's use of crack evidence in the renumbered event 3 as a leak and
his knowledge of the hidden log as uncertain. It also flagged the captain's
knowledge of falsification, although he could know his own actions before
the opening. In the intact version it accepted all eight traces, leaving
the earlier pilot's question about Elias knowing the profit motive unexamined.
A supported trace cannot rule out a different missing fact.

The control audit questioned how Marco knew about pressure from the director
and the junior engineer's job risk. These may be prior workplace knowledge.
Check such flags against the outline before calling them contradictions.

All nine local calls completed with 18,123 input tokens, 69,381 output tokens,
no failures or retries and US$0 provider cost. The private replay files stay
under the ignored `runs/structure-review` directory.
