# Constructing a planning brief

Start the [local Qwen server](local-llm.md) on IPv4 loopback port 5001 with
32,768 tokens of context. Use the project's pinned uv from the repository root.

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
