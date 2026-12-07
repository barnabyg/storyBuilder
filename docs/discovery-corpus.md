# Prepare the 50 discovery stories

From the repository root, with the project's pinned uv and [local Qwen 4](local-llm.md)
loaded in KoboldCpp on localhost port 5001 with 65,536 tokens, run

```powershell
uv run nde patterns prepare-discovery
```

Expect **50 accepted, 0 excluded** and exit code zero. The first run needs internet
access for missing Project Gutenberg editions. The command stores raw books under
`.nde/pattern-sources/raw` and writes `.nde/discovery/report.json` with word,
paragraph and prompt counts and exclusion reasons. It uses the loaded tokenizer
without generating text. Check the loaded model before comparing counts.

Only proceed to encoding after a successful check. The
[manifest](../data/manifest.discovery.yaml) already works with Draft 2 and the
default raw directory. Extraction happens again identically at encode time.
Use a new output directory for new runs. The screen leaves the manifest intact,
even if some stories fail. A nonzero exit means review the diagnostics before
using it. A setup error can precede report writing, so check the exit code.

For an independent download add `--raw-dir .nde/fresh/raw --report .nde/fresh/report.json`
with unused paths. Compare reports under the same model. On 7 December 2026
all 16 books matched their pinned hashes after reacquisition. Both runs
accepted all 50 and produced identical reports. Lengths ranged from 1,208 to
9,805 words and initial prompts from 5,367 to 17,385 tokens.

## Try one discovery blueprint

With the same prerequisites, run this from the repository root in PowerShell 7.
It checks the corpus first and keeps trial results outside the pilot.

```powershell
uv run nde patterns prepare-discovery && uv run nde blueprints draft-define configs/local/discovery.yaml --batch-seconds 7200 --max-new 1 --out runs/blueprints/discovery-smoke
```

Expect one saved definition on a fresh run. Repeating verifies it and attempts
the next story. See the [study specification](blueprint-study-v1.md) and
[batch recovery instructions](blueprint-batches.md). A changed manifest needs
a separate batch directory.

## What the sample represents

These 15 authors belong to discovery. Keep them out of future author validation.
The eleven [comparison stories](../data/manifest.format-study.yaml) retain
their original bytes and boundaries via the main Gutenberg host. The remaining
39 broaden genre and length coverage using named collections. Collection
inclusion is weak selection evidence. This convenience sample heavily represents
English-language collections and repeated authors. Independent critical acclaim
has not been established for each story. Revisit selection evidence when expanding.

We omitted the fourteen earlier format holdout texts and the three protected
G-schema authors. We also passed over *Cupboard Love* and *In the Library*
because illustration captions interrupt their prose. No new validation stories
are assigned here.

## Rebuild or extend

- The manifest records the Gutenberg number, URL, edition byte hash, US rights
  basis and exclusive line boundaries. Check rights locally before reuse,
  including translations. Publication years may refer to collection publication.
  Verify first publication independently before historical analysis.
- The [review records](../data/manifest.discovery-review.yaml) give edition
  titles, translation credits, selection reasons and hashes of the extracted
  UTF-8 paragraphs joined with two LF characters and no trailing newline.
  For Maupassant, only collection-level translation credits are known.
- To add material, supply matching files with `--manifest` and `--review`.
  Inspect the start and end in the pinned edition and the extracted paragraphs
  before recording the text hash. Use one-based line numbers after LF
  normalisation. Exclude both boundary lines. Select prose around captions,
  epigraphs or adjacent poems where needed. The shared extractor unwraps
  paragraphs, drops apparent leading headings and normalises text.
  Check that the first paragraph survived this heuristic.
- A changed edition fails its raw hash check. Preserve the old copy for replay.
  Recover matching bytes or review and version the new boundaries and hashes.
  Do not silently substitute an edition.
- Screening flags changes against the reviewed extraction, suspicious endings,
  common editorial markers and repeated text after ignoring punctuation, case
  and spacing. A full sentence can still be cut short at a paragraph boundary.
  Inspect completeness and alternate translations or retellings separately.
- The initial context check counts numbered text, instructions and schema using
  the local tokenizer, allows 32 framing tokens per message and reserves 24,000
  output tokens within the smaller of the loaded context and 65,536. Repair
  prompts can be longer. Repeat screening if the encoding profile changes.

Offline regression coverage lives in the discovery and pattern tests. Fixtures
exercise the CLI, altered or incomplete extracts, duplicates, editorial material,
context overflow and historical comparison membership.
