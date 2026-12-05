# Revised pilot, 5 December 2026

The owner approved #135 on 5 December 2026 with no presumed leading method.
“Yes, please proceed with #135 on that basis.”

The [repeat design](../examples/brief-pilot/repeat.json) and implementation
b3a9ad8 used fresh draws on the same two development prompts and cores.
Private replay material is in runs/pilot134-repeat. Both model instructions and draws
changed between runs, so differences cannot identify a causal improvement.
The creative seeds themselves stayed fixed.

Local Qwen generated and judged all proposals. The 72 calls consumed
145,374 input and 269,235 output tokens over 14,475 summed call seconds.
Cost was US$0. No retries, repairs, replacements or ending case changes
occurred. Automated tests cover the spelling correction. The report command
returned incomplete as expected for three failed attempts.

## Paired evidence

S means seed only, D direct and B simplified backwards. Each entry shows
reading preference then coherence. A question mark means order disagreement.
A dash means a failed draw prevented comparison. No stable ties occurred.

| Seed | Core | S vs D | S vs B | D vs B |
| --- | --- | --- | --- | --- |
| Garden | Cask | D / D | B / B | ? / B |
| Garden | Tell-Tale | — | — | ? / D |
| Orbit | Cask | S / ? | — | — |
| Orbit | Tell-Tale | — | S / ? | — |

Both guided methods won against the control in the garden and lost on the
moon. Neither head-to-head preference survived reversal. Only six of twelve
pairs survived generation, with three sharing one garden cell. Every
readable pair was included in blind review. Each contrast appears twice,
but four pairs are garden stories. Each reading copy was checked against
the actual outgoing request in its displayed order. Same-model judgements
and overlapping pairs limit inference.

## Blind reading

| Pair | Owner's words | Owner | Model |
| --- | --- | --- | --- |
| 1 | Elana, sounds less contrived | D | D |
| 2 | Julian, sounds more realistic and less contrived. | B | B |
| 3 | B - The Mnemosyne Archive, because the ending is better | D | S |
| 4 | A - The Memory Auditor, no strong preference as both plots were similar | S | S |
| 5 | B - Elana, potential to be quite funny | D | order disagreement |
| 6 | A - The Orderly Allotment Society, as the other story sounded too contrived | D | order disagreement |

Direct won all four appearances, covering three distinct briefs. Elena appeared
twice. The owner chose direct over backwards twice in each pilot. The model
agreed on three of four stable preferences in the repeat. Its two unsettled
comparisons were both direct versus backwards. Pair 4 was a weak preference.
The saved packet text matched an order in each request. Chat added descriptive
headings and lightly edited formatting, capitalisation and repeated wording.

### Corrected interpretation after disclosure

The owner said, “I found the differences between the pilots quite marginal.
The plots were all decent, so I had to find a reason to chose a winner most times.”
The original interpretation gave too much weight to win counts. They record
the direction of a choice. Neither pilot establishes a meaningful improvement
in appeal. Keep the original choices and leave unspecified strengths unknown.
The similarity comment on pair 4 gives no basis for ranking originality as
less important. In future allow no meaningful difference without requiring
a winner or a reason, and distinguish slight from clear preferences.

## Diagnosis

- Two generations omitted the comma before themes, the garden Tell-Tale
  control and orbital Tell-Tale direct. Orbital backwards Cask returned only
  five of fifteen marker keys. Consider a separate matched experiment with
  constrained JSON and explicit required keys. Keep these failures.
- Five of six guided proposals favoured their assigned core in both orders.
  Absolute assigned fit was partial eleven times and poor once. Relative
  recognition still overstates fidelity. Check missing roles and event timing
  before treating structure as preserved.
- All nine shorter knowledge audits completed. Three flagged possible leaks.
  A neighbour's awareness of demolition risk and access to sealed servers
  need better setup. Julian trying to bribe judges need not imply he knows
  they are susceptible. A risky guess can look like a leak. Shorter traces
  also change coverage, so avoid comparing raw leak rates across pilots.
- The sole resemblance flag concerned uncertainty about devices and reveals
  in direct garden Tell-Tale. Uprooted roses and a friendship rule share no
  distinctive concealment or confession sequence with Poe. The outline
  cannot establish originality of eventual prose.
- The model questioned both the direct lunar quantum re-enactment and the
  backwards garden chain of eviction, demolition and bureaucratic rescue.
  It considered a plot contest useful to Julian's conflict. A shorter plan
  alone does not prevent unnecessary complications. Test whether each
  complication changes a decision and whether the ending follows without it.

Proceed with all three methods. No codebook, default,
registered gate or benchmark change follows from these development results.
