# Twelve-brief pilot findings

## Revise and repeat, 4 December 2026

The owner judged six frozen pairs before disclosure. Leave defaults
unchanged. This is exploratory evidence with no registered pass rule.

The [frozen design](../examples/brief-pilot/design.json) used construction
and evaluation prompts from 0e6a2fa, with the existing coherence prompt
called separately in each order. Each independent knowledge audit served
both pairs involving that proposal. See [replay instructions](brief-pilot.md).
The actual requests, final answers, private keys and failures are retained
locally under runs/pilot134. They are excluded from Git. A fresh run can vary.

## Results

S means seed only, D direct and B backwards. Each entry gives reading
preference followed by coherence. A question mark means the orders disagreed.
A dash means no comparison was possible. There were no stable ties.

| Seed | Core | S vs D | S vs B | D vs B |
| --- | --- | --- | --- | --- |
| Garden | Cask | D / S | S / B | D / B |
| Garden | Tell-Tale | D / D | B / ? | ? / D |
| Orbit | Cask | S / S | S / ? | B / B |
| Orbit | Tell-Tale | — | — | B / B |

Direct beat the control on appeal in both garden cells and lost the only
available orbital comparison. Backwards beat the control once in three,
yet beat direct on appeal in both orbital cells. On coherence, backwards
beat direct three times in four. An appeal win can coincide with a coherence
loss. A single missing control removes half the orbital control comparisons.
These repeated uses of two prompts cannot establish a reliable ranking.

Local Qwen3.8-27B Q4_K_M generated and judged everything. Across 96 calls
it reported 196,935 input and 395,508 output tokens, about 6 h 3 min of
summed call time, US$0 provider cost and zero retries or repairs. Eleven
of twelve draws loaded. Ten of twelve planned pairs received both orders
on both questions. The command correctly exited incomplete.

## Diagnosis and proposed changes

- **Construction.** Draw 13410 returned capitalised Bittersweet, outside
  the lowercase ending vocabulary. Preserve the failure. Consider a separately
  versioned, uniformly applied case normalisation with raw outputs retained.
  Inspect whether motives are earned. For example, the garden direct Cask
  judge questioned the evidence for Arthur's protective motive before event 5.
- **Representation.** All eight guided proposals beat the other core on fit
  in both orders. Yet 15 of 16 assigned-core ratings were partial. Only one
  order called orbital backwards Cask strong. All three usable controls
  favoured Cask, including the garden Tell-Tale control. Ending contrast may
  make the relative choice easy. In garden direct Cask the judge cited a
  happy resolution alongside timing and role gaps. Check absolute turn
  evidence and allow explicit grouping of several structural spans within
  a planning scene before proposing any codebook change.
- **Copying.** Three Tell-Tale proposals triggered inspection, garden direct
  and both orbital guided draws. All flagged devices. Orbital direct also
  flagged revelations and sequence. The garden dispute over plot standards
  and the lunar memory mechanisms share irony with Poe but lack the distinctive
  concealment, auditory pressure and confession sequence. Weak evidence of
  copying. Inspect concrete sequences against additional originals before
  generalising. The missing orbital control limits attribution.
- **Judging.** The two orders disagreed once on preference and twice on
  coherence. The garden direct Tell-Tale knowledge audit hit its output
  limit. Each of the other ten audits contained some uncertainty and no
  explicit leak verdict. Missing evidence cannot establish clean knowledge.
  Try shorter actor-specific traces on development material and compare
  blind human preferences before trusting the same-model rankings.

The frozen reading sample covers all four cells and two of each contrast,
with three pairs per seed and per core. It deliberately includes wins and
losses.

## Blind reading

| Pair | Owner's words | Owner | Model |
| --- | --- | --- | --- |
| 1 | Elena because it sounds more realistic. | S | B |
| 2 | Nadia, sounds more interesting | D | D |
| 3 | Elara because AI is an interesting topic | D | B |
| 4 | The AI Director, more realistic | D | B |
| 5 | The Dust Storm Incident, sounds more interesting | S | S |
| 6 | Elena, realistic plot | S | D |

Agreement was 2/6. The owner chose direct twice against backwards and
seed only twice against backwards. Direct and seed only split their two
comparisons. The model favoured backwards in both head-to-head comparisons
with direct. Two realism votes were for the same Elena story. The reader
saw condensed descriptions and the model saw full briefs, so presentation
may explain part of the difference. Preserve both the generated packets
and the actual presentation texts, private key, history and comparison
under runs/pilot134/owner. These preferences do not rate finished prose.

The owner clarified, “Yes, my preference is interesting and realistic.
AI generated stories can sometimes be over-complicated.” This is a general
concern. No individual complexity ratings were supplied.

The decision was “Revise as proposed and repeat the pilot before expanding”.
Keep direct construction, simplify backwards planning, assess plausibility
and unnecessary complication separately, handle ending-label case, shorten
knowledge traces and show the same reading copies to both judges. Freeze
the original run. The repeat still requires review before expansion.
