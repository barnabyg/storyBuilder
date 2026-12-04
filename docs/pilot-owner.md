# Blind reading for the 12-brief pilot

Run this once from the repository root with the pinned uv after the pilot
report is final, including any failed attempts. It runs offline.

```powershell
uv run python -m nde.blueprints.pilot_owner runs/pilot134 prepare
```

Expect numbered text files in `runs/pilot134/owner`. Show only the first
file. Ask which story the reader prefers and why, then wait. Repeat one
pair at a time. Keep all other files, rankings and diagnoses private until
every preference has been recorded.

The sample uses up to six readable pairs. It prioritises including a guided
win and a non-win against a control, counting order disagreement as a
non-win for selection only. It then balances method contrasts, seeds and
cores, favouring coverage of all four cells. Each contrast starts with a
random orientation and alternates thereafter. The private key freezes
the order, labels, AI verdicts and reading-copy checksums. Keep this key
and the exact packets for replay. The sample deliberately includes different
outcomes, so agreement here cannot estimate agreement in the population.

## Facilitator records

Use the same command prefix through the run directory, replacing `prepare`
with the applicable arguments below. These are examples only.

- `answer 1 B "B feels more urgent"` records the exact words and the
  corresponding choice. Accept A, B, tie or unknown. Never infer a tie from
  uncertainty. Repeat with the same number for a correction. Preserve the
  full response, including qualifications. Leave an unanswered pair pending.
- `compare` requires every answer and marks disclosure. Read
  `owner/private/comparison.json` for agreement on the last blind preference,
  alongside the latest corrected reading. Missing or conflicting AI orders
  remain unsettled. Later corrections cannot overwrite blind preferences.
- Present evidence and proposed changes, check the summary with the owner
  and ask for an explicit decision. Only then use, for example,
  `decide revise "Revise the method and repeat the pilot"`. Choices are
  scale, revise and stop. No decision means pending. Nothing launches expansion.

The private history is append-only JSON Lines in recording order. Retain it
with the report. Rerun `compare` after corrections and reconfirm any affected
decision. A recorded answer covers only what the reader actually said.
