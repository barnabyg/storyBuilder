# Paid gate tests: pilot first, stop when settled

A standing rule from the owner, 30 November 2026, after Stage 2 spent US$27.45 to fail
with 7 wins where 15 were needed. A development pilot had already pointed to a fail.

A **gate test** is any registered run with a pass rule, such as a number of judged wins
on held-out briefs. Every gate test follows both steps below.

## 1. Pilot before registering

Run the same versions, models and judge on at least 10 development-brief pairs. Count
the pilot's wins under the gate's own rule: judged wins in both orders, with ties as
non-wins.

Then work out the **chance of passing**: the beta-binomial predictive probability that
the gate reaches its required wins, with a uniform Beta(1, 1) prior updated by the
pilot's wins and non-wins:

```python
from math import exp, lgamma


def chance_of_passing(pilot_wins: int, pilot_pairs: int, need: int, pairs: int) -> float:
    a, b = 1 + pilot_wins, 1 + pilot_pairs - pilot_wins

    def log_beta(x: float, y: float) -> float:
        return lgamma(x) + lgamma(y) - lgamma(x + y)

    return sum(
        exp(
            lgamma(pairs + 1)
            - lgamma(k + 1)
            - lgamma(pairs - k + 1)
            + log_beta(k + a, pairs - k + b)
            - log_beta(a, b)
        )
        for k in range(need, pairs + 1)
    )
```

Register the gate only when the chance is **at least 50%**. Below that, improve the
approach on development briefs and pilot again, or put the numbers to the owner. Record
the pilot's run, its wins and the chance of passing in the registration.

For Stage 2, 6 wins of 10 gave a 22% chance of 15 of 20, so the rule would have stopped
it. Development briefs flatter an approach tuned on them, so treat a chance near 50% as
optimistic.

## 2. Stop the registered run once its result is settled

Register a fixed brief order. Write and judge the pairs one brief at a time in that order,
and stop as soon as the result cannot change: when the non-wins exceed `pairs - need`
(a fail), or the wins reach `need` (a pass). Register this stopping rule with the gate, and
report how many pairs ran.

Stopping changes only the cost, never the decision. Stage 2 was settled after 9 of its
20 pairs.

The run tooling writes and judges each run as a whole, so until per-pair tooling exists,
register one story config and one judge run per brief, or run the briefs in order with
their judging in between.
