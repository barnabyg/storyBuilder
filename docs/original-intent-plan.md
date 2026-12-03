# Plan: getting back to the original intent

**Status:** Stages 0–2b done. Stage 2 did not pass on 30 November 2026: structure the AI
invented by itself gave no gain (7 wins each, 6 ties). The owner's
[pattern pilot](#stage-2b-the-pattern-pilot) then tested structure from successful
stories on development briefs: 7 wins, no losses, 3 ties, judged by AI. A full test on
held-out briefs waits for the owner's decision. [Blueprints](blueprints.md) followed.
**Source:** [the proposal](../Narrative_Diffusion_Writing_Engine_Proposal.md), §14, and the
[implementation plan](IMPLEMENTATION_PLAN.md#current-position)

## What "the original intent" means

The proposal defines success (§14) as a system that:

1. takes a creative brief;
2. produces an **editable, multi-layer story plan**, covering what happens, who knows what,
   how relationships and feelings change, tension, theme, and setups that pay off later;
3. writes a short story from that plan; and
4. shows **measurably better reader-rated coherence** than a plan that only lists what
   happens, at a comparable cost.

Diffusion, a model trained to build whole-story plans, was the proposal's research bet,
not a requirement. The proposal says plainly that finding no benefit from diffusion is a
valid result, as long as the project still delivers "an improved structured-planning
tool".

So this plan has three milestones, each worth stopping at:

| Milestone | What it proves | Stages |
| --- | --- | --- |
| **M1. The thesis, tested fairly** | Whether plan structure makes stories more coherent once the continuity problems are fixed: first structure the AI invents (Stage 2, no gain), then structure from successful stories (Stage 2b) | 0–2b |
| **M2. The proposal's product** | Brief → editable plan → story, in Story Builder | 3 |
| **M3. The proposal's research bet** | Whether a trained diffusion planner beats prompting | 4–6 |

M1 and M2 together meet the proposal's fallback definition of success. M3 is the full
original ambition and is the most expensive and least likely to pay off.

### What changes when AI does the reviewing

The owner decided on 29 November 2026 that the reviews will be done by AI, not the owner
(D2). That changes what the results can claim:

- **The proposal warns against this** (§9.10 and §10.3: model critics "should not be
  the sole success measure"). Every result in this plan will therefore say **"judged by
  AI"**, not "reader-rated". That is weaker evidence than the proposal asked for.
- **The project's own earlier check is mixed news.** In G-instr, the AI judge spotted
  every story with deliberately shuffled scenes (10 of 10, the same in both orders), but
  agreed with the owner only 70% of the time, because the owner weighed the prose more
  heavily. An AI judge is good at finding structural damage; whether it tracks what a
  human reader enjoys is unproven.
- **Without a reading-time limit, the tests can be much larger.** That makes the results
  statistically far stronger than four pairs could be, and partly offsets the weaker
  kind of evidence.
- **So the AI reviewer has to earn its place first** (Stage 1b): it must pass tests with
  known answers before any of its verdicts count.

## Where we start

- **Story Builder works.** Its plan has scene beats, character sheets and a scene clock.
  Checks for introductions, timing and knowledge, plus targeted repair, fixed the four
  defects the owner found. In the proposal's terms this is a *beat-level plan with a
  state ledger*. It has none of the other layers.
- **The multi-layer schema exists and passed its review** on 27 October.
- **The layered plans lost G1 twice**, but those stories had no continuity checks or
  repair, and several scored 1 of 5 on coherence. We don't know whether the layers
  failed or whether the prose writer failed to use them (proposal §9.7). The G1 results
  were also dominated by reading order.
- **The blind-comparison, judge and pre-registration tooling exists**, as do the
  refinement, corpus extraction and diffusion code. The last three have only run on tiny
  test data.
- **26 frozen test briefs are unused** (brief-15 to brief-40).

## Stage 0: decisions

### Decisions recorded

All Stage 0 decisions were made on 29 November 2026.

| # | Date | Owner's answer |
| --- | --- | --- |
| D1 | 29 November 2026 | "Yes, reopen it": a new, separately registered thesis test. G1 and its retest stay closed as recorded. |
| D2 | 29 November 2026 | "I think we need to take me out of the testing process. I need the reviews to be done by AI." The owner does no reading or reviewing for any stage. |
| D3 | 29 November 2026 | "Yes, allow DeepSeek": one DeepSeek model may act as the second judge, for judging only. Check its current model ID and price before use; spending still follows D5. |
| D4 | 29 November 2026 | "Yes, 20 and 15": Stage 2 uses 20 pairs, and the layered version passes with at least 15 wins. A win needs the judge to prefer it in both orders (D3a); anything else is a tie, and ties count as non-wins. |
| D5 | 29 November 2026 | "I can give you $20 of DeepSeek and up to $80 of OpenAI": for Stages 1b and 2 together, at most US$20 of DeepSeek and US$80 of OpenAI. Each run still has its own cap, with a rehearsal under US$3 first. Stage 1a development runs stay under the usual US$3 per run. |
| D6 | 29 November 2026 | "Yes, keep the option": diffusion stays a later option, decided at Stage 5 with a costed proposal, and only if Stage 2 passes. If Stage 2 fails, diffusion closes for good. |
| D7 | 29 November 2026 | "Yes, freeze it": the diffusion and corpus code stays in place with no new work until the Stage 5 decision. It is archived to a tag if Stage 5 says no or Stage 2 fails. Existing checks on it keep running. |
| D3a | 29 November 2026 | Replaces D3: "I don't see an issue with using the OpenAI models as a judge rather than DeepSeek. I think the trick is to just use a different, better model." One judge, `gpt-6.2-sol`, a newer model than the writer, `gpt-6.1-sol`. No DeepSeek spend. |
| D8 | 30 November 2026 | "I think we need a mechanism for having confidence in an approach before testing it at that kind of expense," then "Please record the standing rule as described." Every gate test is piloted on at least 10 development pairs first and registered only if its chance of passing is at least 50%, and every registered run stops once its result is settled. See [`agents/test-costs.md`](agents/test-costs.md). |
| D9 | 30 November 2026 | "My problem with your conclusion is that the concept was not that a richer planner structure would help, it was that a planner structure based on the patterns of successful stories would help." The owner then organised the [pattern pilot](#stage-2b-the-pattern-pilot): structural definitions of 20–30 well-regarded public-domain stories, a rulebook from them, a proposed structure with a process for adding text, and new stories. Tracked in [issue 115](https://github.com/barnabyg/storyBuilder/issues/115). |

## Stage 1a: a layered Story Builder (medium effort)

**Goal:** add the proposal's layers on top of what already works, without losing what
already works.

1. Extend the Story Builder plan with the schema's layers, scene by scene: each
   character's visible and hidden goals, relationship changes, who knows what, how
   tension and the reader's feelings should move, theme, motifs, and setups with their
   payoffs. Use the reviewed schema rather than inventing new fields.
2. Give the scene writer only that scene's layers, plus a short summary of the whole
   story's shape, so it isn't overloaded. Keep the plain-style rules.
3. Keep every existing continuity check and repair. Add a **realisation check**: does
   each scene deliver its planned movement, such as tension rising or trust falling?
4. Add a check that every setup has a payoff, and every payoff has a setup.
5. Develop on development briefs only.

**Gate to continue (AI-checked):** on the 10 development briefs, the layered stories
have no more flagged defects of the four kinds than current Story Builder stories, the
realisation check finds the planned layers in most scenes, and the validated reviewer
from Stage 1b doesn't rate them less coherent overall. If they are clearly worse, stop
here: Story Builder as it is becomes the answer, and Stage 3 builds on its current plan.

**Spend:** about US$10–20.

## Stage 1b: a trustworthy AI reviewer (medium effort, before any verdict counts)

Built alongside Stage 1a. Its tests use stories with known answers, so no person is
needed.

1. **Planted-damage test.** Take good stories and make copies with one known fault each,
   using targeted edits so the rest of the prose is unchanged: a character who appears
   without introduction, a character knowing something too early, impossible timing,
   scenes in the wrong order, a contradicted fact, a setup with no payoff, and flowery
   rewriting. The reviewer must prefer the undamaged story in **at least 90% of pairs**,
   in both reading orders. The project used the same approach to test the schema.
2. **Consistency.** It must give the same verdict when the stories are swapped, in at
   least 90% of pairs. Asking again with the same prompt comes from the response cache,
   so the order swap is the test.
3. **Agreement with your past scores.** Report how often it picks the same winner as
   your recorded scores in G-instr, G1 and the retest. This is for information only,
   because reading order swayed your G1 scores, but large disagreement is a warning
   that it measures something different from what you care about.
4. **Judge rules.** Use one judge, a newer OpenAI model than the writer (D3a). Each pair
   is judged in both orders, and the layered story wins only when the judge prefers it in
   both orders; anything else is a tie. The judge sees only the story text, never the
   plan or which method wrote it.
5. **Freeze it.** The judge models, prompts and rules go into the registered protocol
   before any Stage 2 story exists.

**If it fails** after one round of fixes, AI-only reviewing isn't trustworthy enough for
this question. The choices are then a small amount of human reading, or finishing at M2
with no thesis claim.

**Spend:** about US$10–25.

## Stage 2: the fair thesis test (small effort)

**Result, 30 November 2026: did not pass.** Judged by AI on held-out briefs brief-15 to
brief-34: layered 7 wins, current Story Builder 7, 6 ties, against 15 layered wins
required. The layered stories cost about 80% more. See [Stage 2](stage2.md).

**What it shows, and what it does not.** The layers were invented by the AI from its own
general sense of stories; nothing in them came from studying real, successful stories.
So Stage 2 shows only that structure the AI invents by itself does not make stories more
coherent. It does not test the proposal's premise, that structure based on the patterns
of successful stories helps. The owner pointed this out on 30 November 2026, and
[Stage 2b](#stage-2b-the-pattern-pilot) tests the premise.

**Question:** with continuity fixed in both, do the extra layers give more coherent
stories, as judged by the validated AI reviewer?

- **Compare** Story Builder as it is now (beats, sheets and clock) against the Stage 1a
  layered version.
- **Hold equal:** the model, the repair tries, the length and the briefs. The layered
  version also pays for its bigger plan; the report shows both costs.
- **Use fresh briefs:** brief-15 to brief-34 from the frozen test set, never used before.
  Story Builder currently refuses test briefs, so this needs a registered gate path.
- **Register everything** first: the briefs, the models, the frozen reviewer from
  Stage 1b, and the rule from D4.
- **Report** coherence wins, each of the four defect types and cost, all labelled
  "judged by AI".

**If it passes:** the core thesis has its first real evidence, and M1 is met. Continue to
Stage 3 with the layered plan, and Stages 4–5 become worth considering.
**If it fails:** structure the AI invents by itself does not help, against a strong
baseline. Stage 3 uses the current plan, and the trained-model track closes under D6.

**Spend:** about US$30–75.

## Stage 2b: the pattern pilot

Organised by the owner on 30 November 2026 (D9) and tracked in [issue 115](https://github.com/barnabyg/storyBuilder/issues/115). It tests the
premise Stage 2 did not: structure taken from well-regarded stories, not invented by the
AI. It needs no trained model.

1. **Structural definitions and analysis.** Break down about 25 well-regarded
   public-domain short stories into structural definitions: the skeleton of each story,
   not its words. Check the breakdowns against the owner's three approved G-schema
   breakdowns, which stay out of the 25. Analyse the definitions into a rulebook, each
   rule with how many stories follow it.
2. **A structure, then text.** For a new story idea, propose a skeleton that follows the
   rulebook, fill it with the idea, and write it with Story Builder's existing writer
   and checks.
3. **New stories.** Write a pattern-based story for each of the 10 development ideas and
   have the validated judge compare each with current Story Builder's story.

Under D8, a full test on held-out briefs follows only if the pilot gives at least a 50%
chance of passing. **Spend:** about US$15–20, which needs the owner's approval.

**Result (1 December 2026, judged by AI):** the pattern-based version won 7 of 10 pairs,
lost none and tied 3, for about US$7.60. That is a 39% chance of passing the full test,
below the standing rule's 50%, so the full test (about US$12) waits for the owner's
decision. See [the pattern pilot](patterns.md). The owner then asked for
[blueprints](blueprints.md) ([issue 118](https://github.com/barnabyg/storyBuilder/issues/118)):
a coded record of a story's structure that many stories can be encoded into and new
stories decoded from.

## Stage 3: an editable plan in Story Builder (medium to large effort)

This is the proposal's product (§8 and §12: "the most valuable output may be an editable
story plan"). It's worth doing whatever Stage 2 finds, so **3a and 3b can start alongside
Stage 1**, on the current plan.

| Step | What you'd be able to do |
| --- | --- |
| 3a. Plan first | Press **Plan this story**, see the plan as scene cards and character sheets before any prose is written, and see why each scene exists. |
| 3b. Edit | Change a scene, a character or the ending. Checks re-run at once and point out anything that now breaks, such as a character knowing something too early. |
| 3c. Lock and regenerate | Lock the scenes you like and regenerate the rest, for example "keep the beginning and ending, redo the middle". The existing revision tooling already supports this for plans. |
| 3d. Alternatives | Ask for two or three genuinely different plans for one idea and pick one. |
| 3e. Write from the approved plan | The story follows your plan. Any change the writer wants to make is shown to you, not made silently (§6.4). |
| 3f. Shape the feel (layered only) | Ask for changes like "slower dread" or "one moment of false hope before the end". |

Each step is tested by agents in a real browser, from the form to the saved story, like
the current Story Builder tests. You can try each step whenever you like, but it isn't
part of the testing.

**M2 is met when** Story Builder takes an idea to an edited plan to a finished story,
tested end to end.

## Stage 4: iterative refinement (only if Stage 2 passed)

The proposal says to establish iterative refinement before any diffusion (§6.2). A
critic finds weak scenes in the layered plan, and the planner revises them. That tooling
exists for the old plan format and would be moved onto the new one.

- **Test:** the same design as Stage 2, refinement against one-shot layered planning.
  Only 6 unused test briefs will remain, so 20 new briefs must be drafted, checked by AI
  and frozen before any stories are written.
- **If it fails:** the one-shot layered planner is the bar that diffusion would have to
  beat.

**Spend:** about US$30–75.

## Stage 5: the diffusion go/no-go (only if Stage 2 passed)

Before any training, three things are needed, and each can fail:

1. **Corpus extraction (G2).** Extract layered plans from public-domain short stories and
   check their accuracy by AI, against the three annotations the owner approved for the
   schema review, with two model families. The tooling exists; it has never run for
   real.
2. **A real model and computer.** Choose a local model and measure whether training fits
   on available hardware. A GPU is likely; none is planned yet.
3. **Reconstruction (G3).** Show that a trained model can rebuild damaged plans better
   than a matched left-to-right model.

**Recommendation:** treat this as a separate decision, with a costed proposal, after
Stage 4. Given the results so far, it's the step least likely to pay off. If it's a no,
archive the frozen code (D7) and finish at M2.

## Stage 6: the final comparison (only if Stage 5 went ahead)

The trained planner against the best of Stages 2–4, on fresh briefs, at equal cost,
judged by the validated AI reviewer. Any claim outside this project would need human
readers.

## Summary of spending

| Route | Your time | Spend | Ends at |
| --- | --- | --- | --- |
| Stages 0–3 | decisions only | about US$50–120 | M1 and M2: the proposal's fallback success, judged by AI |
| plus Stage 4 | decisions only | about US$30–75 more | Strongest non-diffusion planner |
| plus Stages 5–6 | decisions only | not yet costed, plus compute | The full original bet |

Costs assume `gpt-6.1-sol` at medium thinking, which wrote continuity stories for about
US$0.25–0.60 each. They are estimates; each run is capped by its budget.

## Main risks

- **The AI reviewer measures the wrong thing.** It may reward visible structure over a
  story that reads well, or favour the layered stories because they show their planning
  more. Mitigations: the planted-damage test, a judge that is a different model from the
  writer, both reading orders, and a judge that never sees the plan.
- **Overloaded writer.** More layers may bring back flowery or muddled prose. The
  continuity checks stay in place, and the planted-damage test includes flowery
  rewriting.
- **Weaker evidence than the proposal asked for.** "Judged by AI" isn't "reader-rated".
  Results must say so wherever they are reported.
- **Scope creep in Story Builder.** Build Stage 3 one step at a time and stop when it's
  useful enough.
