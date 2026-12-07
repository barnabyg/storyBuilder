# Does a proposal retell the source?

For existing dense runs follow the [historical replay instructions](local-llm.md) before resuming. Use fresh output paths for Qwen 4.

Run this private check after generation. Compare each finished brief and
outline separately with the same original, including the seed-only control.
A late reversal or a hoped-for ending is weak evidence. A grievance, a
flattering invitation to authenticate a rarity, repeated appeals to rivalry
and a distant confession in the same order deserve a closer reading.

## Reproduce the Cask example

From the repository root, use the pinned uv and start [local Qwen](local-llm.md)
on IPv4 loopback port 5001 with 65,536 tokens of context. This command reuses
or prepares the two [ferry draws](brief-construction.md) and writes a fresh
report. If missing, it downloads just the required Project Gutenberg volume
and checks it against the [pattern manifest](../data/manifest.patterns.yaml).

```powershell
& {
    $root = 'runs/brief-demo'
    $baseline = "$root/brief-16823629181805491360"
    $guided = "$root/brief-13766891710860140643"
    if (!(Test-Path "$baseline/dev")) {
        uv run python -m nde.blueprints.construct examples/creative-seed.json $root
        if ($LASTEXITCODE) { throw 'Seed draw failed' }
    }
    if (!(Test-Path "$guided/dev")) {
        uv run python -m nde.blueprints.construct examples/creative-seed.json $root --core data/blueprints/core/cask-of-amontillado.sbf
        if ($LASTEXITCODE) { throw 'Direct draw failed' }
    }
    $out = "runs/source-check-$([guid]::NewGuid())"
    Write-Output "$out/result.json"
    uv run python -m nde.blueprints.source_review $guided $baseline $out --fetch-source --probe examples/source-review/festival.json --probe examples/source-review/choir.json
}
```

Use a fresh output directory each time. Expect four separate local xhigh
assessments. The two optional hand-written examples test opposite mistakes.
The festival changes names and setting while retaining a distinctive chain
of events. The choir keeps the first-person viewpoint, ten scene roles,
late reversal, decisive action, final pressure, hoped-for resolution and
distant coda. Its concert and labour bargain have different causes.

## Reading the private report

- Keep the whole output directory out of blind review and generation.
  `key.json` identifies candidates and the source edition. The program checks
  that the saved blueprint projects to the assigned structure, the baseline
  shares the creative seed, and the source file matches the manifest checksum.
  It trusts the saved blueprint's source attribution.
- Each versioned call record contains the exact prompt, source prose, anonymous
  proposal, settings, draw seed, final response or error, elapsed time, token
  usage when returned, retries and provider cost. No method, path, mapping or
  construction notes are sent. Story details can still suggest their origin.
- `result.json` separates shared structure from five comparisons. Inspect
  any possible, strong or uncertain parallel in both texts. A flag requests
  human judgement. A failed call remains missing, the remaining comparisons
  run and the command exits unsuccessfully.
- Qwen also generated the ferry proposals. This same-model screen can miss
  copying or overstate common tropes. It cannot establish intent or clear a
  story against other sources. Use the separate two-order coherence and
  character knowledge checks for those questions.
- For longer originals, check that the complete request fits the local
  context alongside the 24,000-token response allowance. The client does
  not split long stories. Discard any assessment based on truncated input.

## Local pilot, 4 December 2026

Qwen flagged the festival retelling as strong on all five dimensions. The
recording replaces wine, yet the critic's pride, rival expert, cough, descent
and much later confession remain in sequence. The judge found no concern in
the choir, the direct ferry draw or the seed-only ferry control. These four
examples cannot estimate detection accuracy.

**For human inspection**, check the festival revelation against the original
ending. The judge treated Fortunato's joke as sincere and even claimed in the
choir comparison that he died believing it. His later plea leaves that reading
uncertain. The parallel in what the characters say is clearer than the parallel
in what they believe. The judge marked no uncertainty itself.

The local records are in `runs/source-review` and, for the supplementary
choir check, `runs/source-review-original`. Both are ignored by Git. Replaying
the four answers together reproduced the exact request bodies and assessments.
The four calls used 18,579 input and 13,121 output tokens at US$0 with no
failures or retries. The largest prompt used 4,837 tokens and fit the context
with the full response allowance.
