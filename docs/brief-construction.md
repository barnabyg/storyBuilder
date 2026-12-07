# Constructing a planning brief

For existing dense runs follow the [historical replay instructions](local-llm.md) before resuming. Use fresh output paths for Qwen 4.

Start the [local Qwen server](local-llm.md) on IPv4 loopback port 5001 with
65,536 tokens of context. Use the project's pinned uv from the repository root.

```powershell
uv run python -m nde.blueprints.construct examples/creative-seed.json runs/brief-demo --draw 2400
```

Expect a stable brief ID. Its directory is a standalone benchmark root.
The command reloads the dev YAML through the ordinary loader. Only share the
brief content for blind review. Withhold IDs, paths and the entire private
directory, including the outline, exact request, final answer, usage, elapsed
seconds and failure details. A different draw changes the sampling seed and ID.
Use a fresh output root to replay the same draw. Sampling may vary across servers.

The seed accepts only genre, theme and setting. Write neutral values since free
text can itself suggest a plot. Generation gets one call, thinking off, temperature
0.8, 6,000 output tokens and no repairs or retries. Length guidance is prompted.
The fixed local endpoint ignores provider and proxy environment overrides.
Provider cost is US$0. Failed transport may leave usage unknown.

To screen any two draw directories, pass their paths and a fresh private output
directory to `uv run python -m nde.blueprints.screen_pair`. Expect two xhigh
coherence comparisons in opposite orders and a separate knowledge audit for
each outline. Disagreement stays explicit. This same-model screen cannot
establish human preference or rule out knowledge gaps.

## Direct construction

Assign a saved core explicitly. From the same root run

```powershell
uv run python -m nde.blueprints.construct examples/creative-seed.json runs/brief-demo --core data/blueprints/core/cask-of-amontillado.sbf
```

Repeat with `tell-tale-heart.sbf` for a contrasting ending. The model sees
only the seed, decoded structural fields, instructions and schema. The source
snapshot stays private. Check the private construction mapping against the
numbered outline events (starting at 1). Validation checks marker coverage
and event references. Whether the proposed events realise the structure
requires judgement. An unusual structure may itself be recognisable.

## Working backwards

From the repository root run

```powershell
uv run python -m nde.blueprints.construct examples/creative-seed.json runs/brief-demo --core data/blueprints/core/cask-of-amontillado.sbf --backwards
```

Repeat with `tell-tale-heart.sbf`. No baseline or direct run is required.
Inspect private/plan.json for ending obligations, prerequisites, forward
causal and knowledge checks, and outstanding conflicts. These are the model's
claims. The plan, mapping, brief and outline share the same single response
allowance as the other methods. Extra notes consume some of that allowance.
The requested field order encourages backward construction but cannot prove
how the model arrived at the story.

## Evaluating the same draws

For the frozen twelve-brief comparison and blind owner checkpoint, see
[the pilot instructions](brief-pilot.md).

Keep the draw directories intact. Each evaluation reads a different selection
of the saved material. Use a fresh output directory for each comparison.

| Question | What the judge sees | What to inspect |
| --- | --- | --- |
| [Which story would you read?](creative-review.md) | The seed and two briefs | Preference in both orders and reasons for each choice |
| [Do the events support the structure?](structure-review.md) | One brief and outline with two anonymous cores, then the story alone for the knowledge check | Fit in both orders, missing evidence and what each actor could know |
| [Does this retell the source?](source-review.md) | The original and one proposal at a time, including a seed-only control | Specific parallels, differences and uncertain cases |

For blind owner review, share only the creative comparison's `pair.txt`.
Collect the reader's preference before showing the key, model results or
pilot findings. Keep source material inside the resemblance evaluation.
None of these judgements changes a draw. Report the three outcomes separately.

## Ferry pilot, 4 December 2026

All five first attempts loaded as ordinary dev briefs. Each used the example
seed, draw 2400 and local Qwen3.8-27B Q4_K_M. Generation cost US$0. The saved
requests contained no source labels or encoder metadata. The baseline supplied
no plot values. Each guided response mapped all 15 assigned markers to existing
events. Input and output counts below are provider tokens, including notes.

| Method | Core | Brief ID after `brief-` | In | Out | Proposed ending |
| --- | --- | --- | ---: | ---: | --- |
| Seed | None | 16823629181805491360 | 1040 | 935 | Elena saves the ferry and loses a colleague's trust. |
| Direct | Cask | 13766891710860140643 | 1701 | 1717 | Elias calls for rescue and everyone survives. |
| Direct | Tell-Tale | 1991046594542918008 | 1692 | 1763 | An audit clears Elias but costs his friend the job. |
| Backwards | Cask | 8643580889727162754 | 2140 | 2984 | Mara intervenes and vindicates her loyalty. |
| Backwards | Tell-Tale | 734092100445911991 | 2131 | 2530 | Aris tries to shield his team and faces public blame. |

Both guided methods changed the outcome with the assigned ending. Check the
direct Cask mapping at M15. It claims a reflection weeks later, although the
referenced outline event ends at rescue. Both backwards plans reported no
unresolved conflicts. Inspect those claims independently too. All five stories
converged on workplace safety, so this single seed says little about variety.

Replay records stay in the local `runs/brief-demo` directory, which Git ignores.
The examples above regenerate the inputs from tracked files. Use a fresh root
if those draws already exist. For example, after generating the seed and direct
Cask draws, run this from the repository root for the two-order screen

```powershell
uv run python -m nde.blueprints.screen_pair runs/brief-demo/brief-16823629181805491360 runs/brief-demo/brief-13766891710860140643 runs/brief-demo/seed-direct
```

Read `result.json` in the last directory. Left and right follow the command
arguments even when the judge sees the reverse order. Keep this development
example separate from the later blinded experiment. It reuses a baseline and
has no registered pass rule.

### Same-model screening

| Local result directory | Left | Right | Coherence across orders |
| --- | --- | --- | --- |
| seed-direct | Seed | Direct Cask | Direct Cask twice |
| backwards-seed | Backwards Cask | Seed | Disagreement, second item each time |
| direct-backwards | Direct Tell-Tale | Backwards Tell-Tale | Direct Tell-Tale twice |

Qwen found no knowledge gap in the baseline on either presentation. It returned
**uncertain** for every guided outline. In the Cask pair of examples, how does
Elias know the captain's profit motive, and how does Mara learn of the shortcut
plot? In the Tell-Tale examples, what can the auditor verify about Elias, and
why does Aris expect layoffs? These are questions for review. A coherence win
does not settle them. The generator also judged its own work, and the three
comparisons cover different pairs. They cannot rank the methods reliably.

Across five generation calls, six xhigh comparisons and six separate xhigh
knowledge checks, the local server reported 26,002 input and 50,826 output
tokens. All 17 calls completed at US$0 with no failures, retries or repairs.
Elapsed times include waiting for the shared server. No stories were drafted,
no human preferences collected and no registered results changed.
