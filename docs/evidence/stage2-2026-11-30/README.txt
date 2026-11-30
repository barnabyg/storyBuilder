Stage 2, the thesis test, did not pass on 30 November 2026.

Protocol: benchmark/prereg/stage2-layered-20261130.json, committed and pushed as 840656e
before any story was written. Current Story Builder (continuity) against the layered
version on held-out test briefs brief-15 to brief-34, judged by gpt-6.2-sol with
judge_coherence v1. The layered version needed at least 15 wins of 20 in both orders.

Result: layered 7 wins, continuity 7 wins, 6 ties. decision.json is the output of
  uv run nde review compare stage2-layered-20261130 --protocol benchmark/prereg/stage2-layered-20261130.json

Stories: run 20261130T155521Z-stage2-layered-20261130-69ddc9, the last of ten capped
runs (each under US$3; later runs reuse earlier calls from the response cache). All 40
stories finished. Stories cost US$26.77 in new spend; at list price per version, about
US$9.75 for continuity and US$17.68 for layered.
Judging: run 20261130T164037Z-stage2-judges-20261130-a55c2e, US$0.68.
Batch: stage2-layered-20261130, shuffle seed 2503.
The runs and batch are kept locally under runs/ and batches/, which git ignores.

Automated continuity flags left after repair (character introduction, description,
timing, knowledge): continuity 41, layered 52. The layered version also left 26 of its
own layer flags. These are diagnostics only.

This is the judgement of one AI judge, chosen and validated under the owner's decisions
of 29 November 2026. It is not a reader-rated result.
