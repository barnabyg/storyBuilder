# Which story would you prefer to read?

Use two [constructed briefs](brief-construction.md) with the same genre, theme
and setting. Two independent seed-only draws work too. The comparison rejects
different seeds or a repeated brief ID. It never needs outlines or source text.

## Try the ferry example

Start [local Qwen on KoboldCpp](local-llm.md) on port 5001 and use the pinned
uv. Run this PowerShell command from the repository root. It reuses the two
pilot draws if present, otherwise generates them. It always creates a fresh
review directory and prints the path to the blind reading copy.

```powershell
& {
    $root = 'runs/brief-demo'
    $left = "$root/brief-16823629181805491360"
    $right = "$root/brief-13766891710860140643"
    if (!(Test-Path "$left/dev")) {
        uv run python -m nde.blueprints.construct examples/creative-seed.json $root
        if ($LASTEXITCODE) { throw 'Seed draw failed' }
    }
    if (!(Test-Path "$right/dev")) {
        uv run python -m nde.blueprints.construct examples/creative-seed.json $root --core data/blueprints/core/cask-of-amontillado.sbf
        if ($LASTEXITCODE) { throw 'Direct draw failed' }
    }
    $out = "runs/creative-$([guid]::NewGuid())"
    uv run python -m nde.blueprints.creative_review $left $right $out
}
```

For other pairs substitute the draw directories in the last command. With
saved draws, append `--export-only` for offline owner review without AI calls.

## Read blind, then restore identities

Give the reader **only pair.txt** under a neutral name. It shows the seed
and two briefs in the same format, with a randomly chosen presentation order.
Record the reader's answer before revealing methods or AI judgements. Inspect
the wording for accidental clues before sharing. The export omits metadata
but cannot disguise a recognisable plot or provenance written into a premise.

The sibling `private` directory is for the coordinator. Keep it separate
throughout review. The files are ordinary local files without encryption.

- `key.json` records the actual assignment of A and B to draw IDs, folders
  and construction inputs. Use this key to interpret the reader's answer.
- Each versioned call record preserves the exact prompt, settings, sampling
  seed, answer or failure, elapsed time, reported tokens and cost. The local
  judge uses xhigh in both orders, with no retries or hosted fallback.
- `result.json` keeps the two raw preferences and six reasons per valid
  decision. Reverse labels refer to the reversed presentation. The overall
  outcome uses the reading copy's labels and includes the winning ID only
  when both calls selected that same brief. Two explicit ties give a tie.
  Other complete splits give disagreement, including a tie against a choice.
  A failed or invalid order gives a missing result and a nonzero exit.
  Export-only runs omit the calls and result.

This measures anticipated reading preference. Assess coherence and character
knowledge separately. The generator also judges its own output. Agreement
across orders cannot establish an independent reader's preference.

## Ferry result, 4 December 2026

Keep this section away from blind readers. In the local `runs/creative-review`
example the judge picked B then A. Both identify the seed-only Elena brief,
`brief-16823629181805491360`, through the private key. Qwen preferred the
personal cost of severed trust despite finding the direct Cask protagonist's
long service a stronger motive. The earlier [coherence comparison](brief-construction.md)
favoured direct Cask on this same pair. The two questions can yield different
answers. No human judgement was collected.

The exported copy and both saved requests omitted draw IDs, source labels,
construction records and outlines. Both xhigh calls completed without retries
at US$0, using 1,434 input and 2,078 output tokens in total. The replay files
stay local. A fresh export may reverse the starting labels.
