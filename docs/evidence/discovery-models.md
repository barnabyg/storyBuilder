# Choosing a blueprint model

This separately authorised follow-up used a $15 budget after the
[local-only pilot for issue 150](../discovery-reliability.md). The pilot
decision stands independently. Paid calls remain paused pending confirmation
of account funding. Replaying the pilot requires no paid calls.

**Use GPT-6.2 Sol as the working default for the next experiment.**
Compare its single pass with separate payoff extraction. Try Astra as
a reviewer on disputed examples if its corrections justify the cost.
Reviewer performance was not tested here. Keep Qwen for free development.
Luna is a cheap option for exploratory work where omissions are tolerable.
Leave the 500 on hold while checking stability and longer texts.

## Complete comparison

Same 11 discovery stories, Draft 4 prompt and schema, seed 2600. OpenAI
used medium reasoning and a 16,000-token completion limit. The saved
local Qwen 4 35B-A3B quantised run used xhigh, temperature zero and 24,000.
All 44 paid blueprints validated on their first call. Qwen needed five
repairs. Seconds are mean summed request latency per story including repairs,
with different models running concurrently. Local hardware and electricity
are excluded. [Per-story measurements](discovery-models.csv) include partial runs.

| Model | USD for 11 | Seconds | Selected links / 11 | All links | Scene checks / 19 | Exact breaks vs Claude / OpenAI |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 4 local | 0 | 313 | 8 | 37 | 18 | 68% / 68% |
| GPT-6 Luna | 0.0373 | 39 | 6 | 32 | 19 | 60% / 66% |
| GPT-6.1 Terra | 0.2452 | 64 | 10 | 43 | 18 | 60% / 65% |
| GPT-6.2 Sol | 0.5163 | 69 | 11 | 73 | 19 | 70% / 86% |
| GPT-6.2 Astra | 1.5983 | 44 | 9 | 74 | 18 | 81% / 93% |

Sol captured the pressure of Eveline's promise without claiming it uniquely
caused her refusal. Qwen made that stronger claim. Luna returned no links
for Eveline. Terra is competitive at half Sol's price but gave fewer links
and weaker historical scene agreement. Astra often chose a different valid
consequence, e.g. sitting over the hidden body rather than confessing.
More links give more chances to hit a target and may include weak ones.
This check measures coverage. It cannot rank overall correctness.

Historical references are saved Draft 2 Claude and GPT-6.2 Sol readings.
The latter favours same-family comparisons. Exact breaks exclude paragraph
one and average the fraction matched in each direction, equally weighting
stories. Two empty lists agree. The simple scene checks below barely
distinguish models. All five located both final disclosures. All still
split much of Araby's introductory background. Avoid using scene counts
or payoff counts as precise properties of stories without sensitivity checks.

## Partial follow-ups and budget

OpenAI returned HTTP 429 with no credits remaining. No further calls were
made after the running jobs ended. The shared ledger and completed call
logs agree on $4.0083164 at configured standard prices, including $2.397
for the main comparison. Actual billing can differ, including caching.
The $15 authorisation was sufficient at observed rates. Account credit
prevented finishing the extra checks. No larger run was launched.

Seed 2610 repeats finished for 6 Luna, 3 Terra, 4 Sol and 5 Astra stories.
On the same three completed by all (Heart, Cask, Désirée), exact scene
break agreement across seeds was 71%, 79%, 93%, 81% respectively.
Exact setup and payoff paragraph pair agreement was 38%, 61%, 67%, 74%
using the same symmetric measure with multiplicities. These tiny samples
suggest that precise payoff timing is sensitive to the run. Matching
locations need not describe the same event.

The main stories average 2,081 words versus 3,873 across the 50.
Longer checks used Black Cat, Birthmark and Speckled Band in that order.
Luna finished three, Terra one, Sol and Astra two each. Sol averaged
$0.062 on its two versus $0.047 on the short set. At those rates 500
single passes would cost about $31 or $23 respectively. Neither estimate
includes review, retries or a representative length distribution.

## Reproduction

The [standard prices](https://developers.openai.com/api/docs/pricing)
in the configs are USD per million input/output tokens, respectively
[Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) 0.10/0.50,
[Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) 1/5,
Sol 2/10 and Astra 8/40. Each invocation has a $3 cap. The shared ledger
has a $13.50 daily cap. It resets daily, so check cumulative spend before
resuming. The remaining 29 outputs are 26 repeats and 3 longer readings.

With funded API access, restored discovery sources and explicit remaining
budget, this example from the repository root resumes Sol's repeat. Existing
saved stories are skipped. A clean checkout incurs fresh charges. Expect
11 definitions when complete. Substitute the corresponding paid config
and cache name for other runs. Raw results and caches remain local.

```powershell
uv run nde blueprints draft-define configs/blueprints/format/paid-6.2-sol-repeat.yaml --ledger runs/blueprints/discovery/model-screen.sqlite --cache runs/blueprints/discovery/cache-6.2-sol-repeat.sqlite
```

## Source checks

Selected before reading the new paid outputs, after earlier Qwen work.
These are analyst judgements on familiar discovery texts. They sample
specific decisions and do not measure general accuracy. Give one point
for each specified break present, one for each continuous paragraph kept
with its predecessor, and one for each named connection represented in
the payoff list. Accept equivalent descriptions and grouped details.
Score the connection separately from precise citations. A missed example
may reflect a defensible choice about importance.

Misses in table order, numbered from one, were Qwen 4, 8, 11,
Luna 1, 4, 5, 9, 11, Terra 11, Sol none and Astra 1, 3.
Credit includes Astra linking persecution to blaming the hands in the
passage explaining concealment. Exclude a different consequence alone.

| Story | Start | Continue | Connection |
| --- | ---: | ---: | --- |
| Tell-Tale Heart | 4 | 18 | Floorboards conceal the corpse and figure in the confession |
| Cask | 4 | 35 | Trowel used for masonry |
| Désirée | 45 | 48 | Unknown parentage makes the accusation possible |
| Bayou | 47 | 32 | Earlier terror or self-imposed boundary gives the crossing significance |
| String | 57 | 43 | Old quarrel explains the witness dispute |
| Window | — | 24 | A distinctive detail in Vera's story identifies the returning party |
| Interlopers | — | 40 | Wine offer advances reconciliation |
| Araby | 25 | 37 | Promise to bring a gift motivates the errand or sharpens failure |
| Eveline | 19 | 24 | Promise to mother bears on leaving |
| Miss Brill | — | 14 | Treasured fur becomes an object of ridicule |
| Hands | 25 | 14 | Earlier persecution explains hiding the hands |

Also inspect whether the final disclosure is located at paragraph 48
in Désirée and 40 in Interlopers. Report separately because the latter
can reasonably be read as a surprise ending without a central hidden truth.
