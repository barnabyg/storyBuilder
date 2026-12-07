# AGENTS.md

## Agent skills

### Issue tracker

Issues live in GitHub Issues for `barnabyg/storyBuilder`, managed via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout: `GLOSSARY.md` and `docs/adr/` would sit at the repo root. Neither exists yet; they are created lazily. See `docs/agents/domain.md`.

### Project hygiene

For hygiene cycle status, retries, setup or disabling its startup trigger, see `docs/agents/project-hygiene.md`.

## Before pushing

Run `nde-verify --quick --no-dashboard` and the affected tests. A local full run often
times out in the tests and misses the gates after them. For a `uv` version mismatch, see
`docs/verification.md`.

## Paid gate tests

Before registering any gate test (a run with a pass rule), pilot it on at least 10
development pairs and register it only if its chance of passing is at least 50%. Make
the registered run stop once its result is settled. See `docs/agents/test-costs.md`.

## Guided owner review

For manual testing or qualitative judgement that needs the owner, use the
one-question-at-a-time approach that worked in the G-schema review:

1. Prepare the inputs, drafts and automated checks first. Present clean,
   readable material; keep technical files and bookkeeping agent-side.
2. Review one item at a time. Let the owner read or try it, then ask one short,
   concrete question per turn and wait for the answer. Reveal the next step
   when needed, rather than handing over the whole test plan.
3. Use brief summaries for factual checks and open questions for interpretation
   or feelings. Accept yes, no, uncertainty or a plain-English correction.
   When something is unclear, show the relevant source context before continuing.
4. Preserve the owner's words and the scope of each answer. Distinguish facts
   from interpretations, character emotions from reader reactions, and action
   from a sense of control. Keep unprovided ratings and uncertain details unknown.
5. Apply feedback as versioned corrections and run the relevant checks. At an
   item checkpoint, show a short corrected summary and ask what is wrong or
   missing. Present remaining material corrections before requesting approval
   of the exact final version; approval of one claim covers only that claim.
6. For comparisons, summarise the agreed patterns in plain language and ask
   whether the differences are meaningful to the owner.
7. When measuring review effort, begin on explicit readiness, pause for breaks
   and agent work, and record actual intervals. Preserve the inputs, feedback,
   approved versions and required replay evidence. Finish with the result and
   any remaining owner work clearly stated.

## Live API testing

Agents may freely use [zero-priced local KoboldCpp](docs/local-llm.md) for development. Default to Qwen 4 35B-A3B UD-IQ4_XS with Jinja and 65,536 tokens. Use xhigh in both orders for first-pass coherence checks and review knowledge leaks separately.

**Paused on 2026-12-02:** the owner's OpenAI account is nearly empty. Make no OpenAI
calls, cached runs excepted, until the owner says it has been topped up.

As of 2026-10-30, agents may run live tests and small experiments against
`openai` provider models without asking the owner first. Set
`budget.per_run_usd` to 3 or less on every run. If a run needs more, ask the
owner, who may well permit it.

More capable OpenAI models may be used for this testing when the task benefits.
Check the model ID and price against OpenAI's current lists first, and put the
price in the config's `prices` table.

This does not cover:

- other paid providers such as DeepSeek, which still need owner approval;
- `budget.allow_unpriced_models: true`, because those calls can't be costed;
- preregistered or gate runs, whose registered models, budgets, samples and
  rules still apply.
