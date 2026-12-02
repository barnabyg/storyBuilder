# Stage 2: the thesis test

Stage 2 of the [plan for the original intent](original-intent-plan.md). The question:
with continuity fixed in both, do the proposal's narrative layers give more coherent
stories, as judged by the validated [AI reviewer](review.md)?

## Registered before any story was written

The protocol is
[`benchmark/prereg/stage2-layered-20261130.json`](../benchmark/prereg/stage2-layered-20261130.json),
committed on 30 November 2026 before any story was written. It fixes:

| Item | Registered value |
| --- | --- |
| Versions | current Story Builder (`continuity`) against the [layered version](layered.md) (`layered`) |
| Briefs | the 20 held-out test briefs brief-15 to brief-34, never used before |
| Writer | `gpt-6.1-sol` at medium reasoning effort, for planning, prose, checks and repairs, in both versions |
| Repair | 2 repair rounds in both versions |
| Story config | [`configs/stage2-layered.yaml`](../configs/stage2-layered.yaml), by checksum |
| Judge | `gpt-6.2-sol` at high effort with `judge_coherence` v1, the prompt that passed the planted-damage check, in [`configs/stage2-judges.yaml`](../configs/stage2-judges.yaml), by checksum |
| Batch | `stage2-layered-20261130`, shuffle seed 2503 |
| Rule | the layered version passes when the judge prefers it in both reading orders in **at least 15 of the 20 pairs**; anything else is a tie, ties count as non-wins, and a missing pair counts as a non-win |

With no real difference, chance alone gives 15 or more wins about 2% of the time.

The continuity and layered pipelines refuse held-out briefs. The story config names the
protocol, and a run goes ahead only if the protocol is committed and unchanged, the config
matches its registered checksum, and the briefs match exactly. `nde review compare`
applies the rule only if the judge config also matches its checksum.

Both versions also pay for planning, and the layered version plans more. The report
shows both costs. A pass would mean the layered plans gave more coherent stories, as
judged by AI, at their extra cost. It would not be a reader-rated result.

## Commands

```powershell
uv run nde run configs/stage2-layered.yaml
uv run nde eval batch stage2-layered-20261130 --seed 2503 --from runs/<last run> continuity --from runs/<last run> layered
uv run nde run configs/stage2-judges.yaml
uv run nde review compare stage2-layered-20261130 --protocol benchmark/prereg/stage2-layered-20261130.json --judge openai/gpt-6.2-sol
```

Each story run is capped at US$3. When one stops at its cap, run it again: stories already
written come from the response cache at no cost. Use the last run once it has all 40
stories.

The batch also holds a Claude judge's verdicts from the [Claude credit trial](claude-trial.md),
so the compare command names the registered judge.

## Result

**Did not pass, 30 November 2026.** The judge preferred the layered version in both orders
in 7 pairs, current Story Builder in 7, and found 6 ties. The rule needed 15 layered wins.

| | Current Story Builder | Layered |
| --- | --- | --- |
| Judged wins, both orders | 7 | 7 |
| Ties | 6 | 6 |
| Cost per story, at list price | about US$0.49 | about US$0.88 |
| Continuity flags left after repair | 41 | 52 |

With continuity fixed in both, the layers did not make the stories more coherent, as
judged by AI, and they cost about 80% more. The development-brief gate had shown 6 layered
wins to 1; on fresh briefs the difference disappeared.

**What this shows, and what it does not.** The layers were invented by the AI from its own
general sense of stories; nothing in them came from studying real, successful stories. So
this result shows only that structure the AI invents by itself does not help coherence. It
does not test the proposal's premise, that structure based on the patterns of successful
stories helps. The owner's [pattern pilot](original-intent-plan.md#stage-2b-the-pattern-pilot)
([issue 115](https://github.com/barnabyg/storyBuilder/issues/115)) tests that next.

Under the owner's decisions, the trained-model track closed (D6), the frozen diffusion and
corpus code was archived to a tag (D7), and Stage 3's editable plan builds on the current
Story Builder plan. See the [evidence](evidence/stage2-2026-11-30/README.txt).
