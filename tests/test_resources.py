"""How run reports account each call: completion, prose, revision or planning.

Kept from the archived Candidate E tests when the diffusion and corpus code was archived
on 30 November 2026 (tag archive/diffusion-corpus-2026-11-30). Old runs still name these
steps, so their reports keep accounting them the same way.
"""

import pytest

from nde.stories.resources import call_category


@pytest.mark.parametrize(
    ("step", "category"),
    [
        ("conditional-completion", "completion"),
        ("imported-conditional-completion", "completion"),
        ("scene-03", "prose"),
        ("story", "prose"),
        ("revision-01", "revision"),
        ("revision-critic-1", "planning"),
        ("imported-channels-scene-0", "planning"),
        ("outline", "planning"),
    ],
)
def test_calls_are_accounted_by_what_they_served(step: str, category: str) -> None:
    assert call_category(step) == category
