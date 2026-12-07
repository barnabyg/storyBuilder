# Resumable local blueprint batches

Use this mode for new Draft 2 runs. Historical definitions remain readable.
The original `draft-define` command without batch options retains its historical
cache and resume behaviour outside batch directories.

## Try one story

From the repository root in PowerShell 7, with the [local model](local-llm.md)
running (Qwen 4, Jinja enabled, 65,536 tokens) and the pinned uv installed,
run this single command. Fetching needs internet access if sources are absent.

```powershell
uv run nde patterns fetch --manifest data/manifest.format-study.yaml && uv run nde blueprints draft-define configs/local/draft2-xhigh.yaml --batch-seconds 7200 --max-new 1 --out runs/blueprints/batch-smoke
```

On a fresh run expect 0/11 verified, then a saved story, repair count and
estimated time remaining for the manifest. Repeat to verify that story and
attempt the next one. Stop with Ctrl+C during generation and repeat to resume.
Only completed stories should count. An already running request may finish on
the separately managed server after the client exits.

## Run unattended

Copy the example config alongside the original. Set its manifest, raw source
directory and a fresh output directory, all relative to the config. Keep discovery
and reserved validation data in separate manifests and directories. Use one
writer per directory. Omit `--max-new` for all pending stories. For example,
allow four days for a large batch, adjusting for measured throughput.

```powershell
uv run nde blueprints draft-define configs/local/my-study.yaml --batch-seconds 345600
```

The optional `--out` is relative to the working directory and overrides the
destination for this invocation only. For agreement and notes, use a reader
config pointing at the actual output. Resume with the original settings.

- Batch mode requires a zero run budget and a zero-priced KoboldCpp thinking
  provider. Check the loaded model and server settings before each run. A
  different reported model stops publication. If the server omits its model
  name, the gateway falls back to the requested name.
- Each pending story gets one attempt per invocation. The example allows two
  structured repairs and up to three transport retries per call. Batch mode
  bypasses response caching so a failed or interrupted story can be tried
  afresh. Verified stories need no inference. The ledger still applies.
- Progress counts successful stories across runs and failures this invocation.
  ETA extrapolates the mean attempt time over unattempted stories, including
  those beyond `--max-new`. It excludes future retries of failed stories.
- Exit 0 means the requested slice succeeded, which can leave pending stories
  with `--max-new`. Source, provider or exhausted repair failures are recorded
  and the run continues, returning 1. Configuration or storage errors stop
  the run. The wall limit stops even a blocked request with exit 124.

## Inspect and recover

`batch.json` binds the source manifest, configuration, resolved endpoint hash,
prompt checksum and schema checksum. Restore the original inputs or choose a
new directory if these change. Preserve server setup separately, including
the quantisation and template settings.

Each completed directory contains the usual definition and call records plus
a receipt binding their hashes to the batch and extracted paragraphs. Resume
checks source bytes, receipts and paragraph bounds before making calls. If a
completed directory fails verification, inspect it and restore a known good
copy or move it outside the batch before retrying. Existing results are never
silently replaced.

The encoder publishes all three files together by renaming a staged directory.
Use a local filesystem supporting hard links and atomic directory rename.
Interrupted staging under `.attempts` is ignored. That directory also holds
per-attempt JSON diagnostics including failures, elapsed seconds, completed
call retries and repairs. A hard stop can interrupt diagnostics, so count
published story directories for results.

Offline CLI checks cover interrupted publication, repair exhaustion, recovery,
changed inputs, damaged results and the wall limit.

```powershell
uv run pytest tests/test_blueprint_bulk.py tests/test_blueprint_draft.py
```

## Local smoke evidence

On 7 December 2026 the Qwen 4 xhigh configuration above ran twice with
`--max-new 1` and a 2,400-second limit in a fresh local directory. The first
run saved *The Tell-Tale Heart*. The second verified that result and saved
*The Cask of Amontillado*. Both calls were uncached, with zero repairs,
transport retries or recorded spend. Nine stories remained intentionally
pending. The interruption and invalid-output cases use offline fixtures.
