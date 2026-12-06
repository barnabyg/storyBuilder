# Blueprints changed endings without a clear gain in appeal

Development comparison #135, 5–6 December 2026

**Stop here for the goal of improving appeal.** Neither guided method merits
replication as a better source of reading ideas. Keep defaults unchanged.
There is no promising appeal method to freeze for #136 and no validation
support for writing the three story arms in #137. This does not establish
equivalence or say whether finished prose would benefit.

If deliberate structural control becomes the goal, test that separately.
Both methods moved endings predictably. A useful next comparison would
give the control the same ending obligation and test whether the blueprint
adds anything beyond it. Leave the codebook alone pending that evidence.

See the [frozen allocation](../examples/brief-pilot/development.json),
[launch and analysis instructions](development-analysis.md) and
[full cell and grouped results](evidence/brief-development-2026-12-06/development.json).
The earlier [owner review](brief-repeat-findings.md) motivated the distinction
between slight and clear preferences. All judgements below come from local
Qwen3.8-27B Q4_K_M, which also generated the briefs. There were no human
ratings of these development pairs.

## Preference and coherence

Of 72 planned pairs, 60 had valid preference votes in both orders.
**Zero** had a clear preference for the same brief twice. Forty-two had
the same slight preference twice. One favoured direct twice at different
strengths. One had no meaningful difference twice. Sixteen changed outcome
when reversed. An unstable vote is not evidence of a tie.

Each row below has 24 planned pairs. The two slight columns follow the
method order in the first column. Mixed means the same winner at different
strengths. Missing includes pairs lost to failed generation.

| Methods | Slight first | Slight second | Mixed | Tie | Changed | Missing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Seed / direct | 11 | 3 | 0 | 0 | 5 | 5 |
| Seed / backwards | 15 | 2 | 0 | 0 | 4 | 3 |
| Direct / backwards | 7 | 4 | 1 | 1 | 7 | 4 |

Independent xhigh coherence screening used the outlines as well. Seed beat
direct 10–5 with four order disagreements, and backwards 11–7 with four
disagreements. Direct beat backwards 10–7 with three disagreements.
All 61 readable pairs received both coherence votes.

### Does one seed or core drive the result?

The frozen clear-win margin was zero for each contrast within every seed
and remained zero after dropping each core in turn. Six deliberately selected
seeds are the meaningful units of variation. Several comparisons reuse
the same proposal. Treating 60 pairs as independent would overstate precision.

As a secondary sensitivity check, count every stable direction including
slight and mixed. For each seed divide first wins minus second wins by
valid pairs, counting ties and disagreements as zero. Average equally
across represented seeds. These are directional margins, not effect sizes
on enjoyment or confidence intervals.

| First / second | All seeds | Range after omitting one core |
| --- | ---: | ---: |
| Seed / direct | +0.51 | +0.40 to +0.61 |
| Seed / backwards | +0.65 | +0.53 to +0.83 |
| Direct / backwards | +0.18 | +0.03 to +0.40 |

Seed had more slight wins than direct in five prompts and drew level in
the garden. It led backwards in all six. Direct's smaller edge over
backwards nearly vanished without Cask. Open Window favoured backwards
3–1 over direct among stable choices. Dropping Open Window removes the
only available market comparison involving direct. Selective missingness
and the judge's reluctance to use clear or tie limit interpretation.

## Structure, originality and knowledge

| Method | Usable / 24 | Cell core preferred / valid fit | Possible resemblance / screened | Knowledge flag / audited | Call hours |
| --- | ---: | ---: | ---: | ---: | ---: |
| Seed | 23 | 8/23 | 1/21 | 9/23 | 11.35 |
| Direct | 20 | 14/19 | 5/18 | 8/20 | 12.22 |
| Backwards | 23 | 17/22 | 6/19 | 9/23 | 13.66 |

For controls the cell core was withheld and is only a reference.
A fit win requires both orders to favour it. Pair calls are divided equally
between methods for cost accounting. Every group cost US$0.

- **Adaptability.** All 11 usable guided Cask briefs specified happy endings.
  All 32 other guided briefs specified twists. Controls produced 16 bittersweet,
  six happy and one twist ending. This is strong control over a label, with
  limited variety within cores. It does not establish that the story earns it.
- **Relative versus absolute fit.** Guided briefs matched their assigned
  core more closely in 31/41 valid comparisons. None received strong
  absolute fit twice. The hotel Open Window direct judge explicitly used
  the rival's incompatible ending. Even restricting to comparisons between
  the three twist cores, guided proposals won 15/21 and controls 5/11.
  This exploratory subset suggests some additional structural signal.
- **Originality.** Twelve screens found possible parallels and none rated
  them strong. Inspect the evidence before calling anything a retelling.
  The market Open Window backwards proposal shares a warning and reversal,
  but a demanded release causes a flood. The original depends on a fabricated
  account and a misunderstood return. The orbital Tell-Tale backwards
  proposal shares concealment and exposure but uses deletion and a public
  glitch. Eight Interlopers checks failed, so its zero flags offer weak
  reassurance. No prose was screened.
- **Knowledge.** All 66 independent audits completed. Twenty-six proposals
  had at least one suspected leak. Some are missing setup. In garden
  Interlopers direct, Elena produces recordings without an earlier recording
  event. That leaves access unexplained but does not prove impossibility.
  Check acquisition before consequential actions and distinguish guesses
  from facts when reviewing these flags.

### Coverage by creative material

Fit counts below include only guided draws with both fit orders. Possible
counts include controls. Changed counts refer to creative preference.
The linked JSON also gives each alternative, both absolute ratings, order
disagreement, uncertainty, method results, tokens and allocated costs.

| Group | Briefs | Valid pairs | Changed | Fit wins | Possible | Knowledge flags | Call hours |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Garden | 12 | 12 | 2 | 6/8 | 3/11 | 1 | 6.53 |
| Harbour | 11 | 9 | 3 | 4/7 | 1/8 | 3 | 7.45 |
| Hotel | 12 | 12 | 1 | 7/8 | 2/12 | 7 | 6.57 |
| Market | 9 | 6 | 1 | 3/4 | 3/8 | 4 | 4.75 |
| Orbit | 12 | 12 | 5 | 7/8 | 2/11 | 8 | 6.21 |
| Radio | 10 | 9 | 4 | 4/6 | 1/8 | 3 | 5.72 |
| Cask | 17 | 16 | 5 | 8/11 | 1/17 | 5 | 8.51 |
| Tell-Tale | 14 | 11 | 4 | 5/9 | 5/14 | 6 | 7.08 |
| Open Window | 18 | 17 | 4 | 10/10 | 6/18 | 6 | 10.01 |
| Interlopers | 17 | 16 | 3 | 8/11 | 0/9 | 9 | 11.63 |

## Failures and replay

All 580 applicable calls finished. Eighteen were unusable. The command
exited incomplete to preserve those gaps. Nothing was replaced or retried.

- Six generations failed. Four direct replies had malformed JSON, three
  on the market prompt. One harbour control omitted themes and ending.
  One radio backwards outline exceeded twelve events. The requested schema
  did not guarantee valid output. Verify actual server grammar enforcement
  on nested examples before considering a uniform repair allowance.
- Three fit orders and seven resemblance calls exhausted the reply limit.
  One more Interlopers source reply lacked a usable thinking response.
  A shorter evidence format deserves a separate comparison against the
  current screen, particularly for Interlopers.
- One reverse creative reply contained invalid JSON. Preserve the other
  order but exclude this pair from two-order preference estimates.

Total usage was 1,135,230 input and 2,451,138 output tokens over 37.23
summed call hours. Provider cost was US$0. A separate bookshop schema
smoke example is excluded. Raw inputs, requests, final answers where
available, timings, keys and failures remain locally in the ignored
runs/development135 directory. The tracked JSON preserves the analysis
without distributing the source texts. Generation used the frozen version
3 request format at 2b2e898. Evaluation used 963abb4. Later recovery
fixes did not change the generation prompts. Repeating the run command
after completion preserved all 1,426 file hashes and every call timestamp.
A fresh run can vary. No registered result or released format changed.
