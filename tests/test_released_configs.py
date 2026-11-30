"""Released config and run-file forms that earlier registrations bind.

Kept from the archived Candidate E tests (tag archive/diffusion-corpus-2026-11-30) when
the diffusion and corpus code was archived on 30 November 2026.
"""

from pathlib import Path

import pytest

from nde.runs.config import load_config
from tests.conftest import REPO
from tests.fake_openai import FakeOpenAI, Json, Reply, completion
from tests.stories import last_user_message, reply_with_story, run, story_config, story_text
from tests.test_baseline_d import BASELINE_D, fake_d


def _provider(body: Json) -> Reply:
    """A story revision, scene prose, and otherwise Candidate D's planner and critic."""
    if "revising your own short story" in str(body["messages"][0]["content"]):
        return completion(story_text(2000), completion_tokens=1000)
    if "Now write scene" in last_user_message(body):
        return reply_with_story(400)
    return fake_d(body)


def test_c_and_d_configs_and_run_files_keep_their_released_form(
    fake_llm: FakeOpenAI, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Hashes of released configs on main before E existed: registrations bind them.
    assert {
        name: load_config(REPO / "configs" / name).hash
        for name in ("stories-bc-equal-budget.yaml", "stories-ab-equal-budget.yaml")
    } == {
        "stories-bc-equal-budget.yaml": (
            # pragma: allowlist nextline secret - a public config content hash
            "eba016f04b345e4850ae97ff0b3df27f4fa34f9a560e1fc7ea0eb73f554f32d8"
        ),
        "stories-ab-equal-budget.yaml": (
            # pragma: allowlist nextline secret - a public config content hash
            "9992188da56dd19fe9b74fe10a3696caef4b50eb8c7eef4e30a29a86993126e5"
        ),
    }
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    fake_llm.default = _provider
    result = run(
        tmp_path,
        story_config(
            fake_llm.base_url,
            [BASELINE_D, {"name": "D2", "pipeline": "baseline_d"}],
            briefs={"ids": ["brief-01"]},
            equal_budget={"conditions": ["D", "D2"]},
        ),
    )
    saved = (result / "manifest.json").read_text()
    assert "resource_policy" not in saved
    assert "local_work" not in saved
    assert not (result / "local-work.jsonl").exists()
    assert "budget_basis" not in (result / "comparison.json").read_text()
    assert "Resource accounting" not in (result / "report.md").read_text()
