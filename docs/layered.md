# Layered stories

Stage 1a of the [plan for the original intent](original-intent-plan.md). The `layered`
pipeline is a [continuity story](continuity.md) whose plan also carries the proposal's
narrative layers. It is exploratory and development-only, like the continuity pipeline,
and it does not change G1.

## What it adds

1. **The same plan first.** It makes exactly the continuity plan call. With the same
   seed and models, the `continuity` and `layered` conditions share one plan, so a
   comparison differs only in the layers.
2. **Layers.** A second planner call adds, without changing any event:
   - the question the story keeps asking, the reader's emotional path, and up to three
     motifs;
   - one to four setups, each planted in one scene and paid off in a later one;
   - for each scene: tension at its start and end (0 calm to 4 extreme), what the reader
     should feel, what each character openly and privately wants, relationship changes,
     who learns what and how, and what is left unsaid.

   Code sends the layers back for repair if they name someone with no sheet or before
   they enter, use an unknown motif, cover the wrong number of scenes, or pay off a
   setup before it is planted.
3. **Plain notes for the writer.** Each scene's writer gets that scene's layers as
   short sentences, never JSON, with the story's question and the reader's journey. It
   is told to show them through action and speech, never to name them. The character
   sheets, scene clock and plain-style rules are unchanged.
4. **A layer check.** Each round of checks adds one more reading. A model reports how
   tense each scene reads at its start and end, and where each planned reveal (R),
   relationship change (C), setup and payoff (S) appears. Code then flags:

   | Problem type | What it flags |
   | --- | --- |
   | `missed_tension` | a scene whose tension moves the other way from the plan, or a planned level scene that moves by more than one step |
   | `missed_layer` | a planned reveal or relationship change the story never shows, or shows in another scene |
   | `missing_setup` | a setup the story never plants |
   | `missing_payoff` | a payoff the story never gives, or gives before its setup |

   These go to the same targeted repair as the continuity problems.

## Running it

```powershell
uv run nde run configs/layered-dev.yaml
```

The config runs both conditions on the development briefs it lists. Keep each run under
US$3 by listing two or three briefs at a time.

Besides the continuity files, each layered story's folder holds `layers.json`, and
`audits/round-<n>/layers.json` holds each layer check's reading.

## The Stage 1a gate

The gate compares the two versions on all 10 development briefs, judged by the validated
[AI reviewer](review.md):

```powershell
uv run nde run configs/layered-gate-dev.yaml
uv run nde eval batch layered-gate-dev --from runs/<that run> continuity --from runs/<that run> layered
uv run nde run configs/review-judges-layered-dev.yaml
uv run nde review compare layered-gate-dev
```

The run is capped at US$3. If it stops at the cap, run it again: stories already written
come from the response cache at no cost, and use the last run, once it has every story.

The layered version passes the gate when its stories have no more flagged problems of
the four continuity kinds than the current version's, the layer check finds most planned
layers, and the judge does not prefer the current version more often than the layered
one.

### Result, 29 November 2026

| Gate condition | Current Story Builder | Layered | Met? |
| --- | --- | --- | --- |
| Continuity problems left after repair (four kinds) | 24 | 36 | No |
| Planned reveals and relationship changes the layer check finds | — | 257 of 257 | Yes |
| Setups planted and paid off | — | 38 of 38 | Yes |
| Judged more coherent (both orders), 10 pairs | 1 win | 6 wins, 3 ties | Yes |

**Two of the three conditions are met, and the first is not.** Most of the layered
version's extra continuity flags come from one story: brief-05's layered story kept 12
timing flags, and the judge found that pair a tie. Without brief-05, both versions have
24. The layered stories cost about US$0.75 each against about US$0.25. The runs were
`20261129T224034Z-layered-gate-dev-v1-e9dc7c` and
`20261129T231309Z-review-judges-layered-dev-37a313`, kept locally.

These are development briefs, judged by AI. They are not the thesis test.

Automated checks guide repair and never establish story quality. Under the owner's
decision of 29 November 2026, stories are reviewed by the validated AI reviewer
(Stage 1b), not read by the owner.
