import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from nde.cli import main
from nde.eval.batch import Key, SealedPair, ShownPair, StorySource, View, write_batch
from nde.eval.judges import JudgeRecord
from nde.files import checksum_lf
from tests.continuity_support import CONTINUITY, fake_continuity
from tests.fake_openai import FakeOpenAI
from tests.stories import stories, story_config

BRIEFS = ["brief-15", "brief-16"]


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)  # noqa: S603, S607


def _commit(repo: Path, message: str = "register") -> None:
    _git(repo, "add", "-A")
    _git(
        repo,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-qm",
        message,
    )


def _protocol(repo: Path, **changes: Any) -> dict[str, Any]:
    config = repo / "configs" / "stage2.yaml"
    judges = repo / "configs" / "judges.yaml"
    protocol: dict[str, Any] = {
        "id": "stage2-test",
        "registered": "2026-11-30",
        "story_config": "configs/stage2.yaml",
        "story_config_sha256": checksum_lf(config.read_bytes()),
        "judge_config": "configs/judges.yaml",
        "judge_config_sha256": checksum_lf(judges.read_bytes()),
        "judges": ["openai/judge"],
        "split": "test",
        "briefs": BRIEFS,
        "batch": "stage2",
        "batch_seed": 5,
        "conditions": ["continuity", "layered"],
        "winner": "layered",
        "min_wins": 2,
        "rule": "layered wins at least 2 of 2 pairs",
        "owner_decisions": ["D1"],
    }
    return protocol | changes


@pytest.fixture
def repo(tmp_path: Path, fake_llm: FakeOpenAI, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("FAKE_API_KEY", "test-key")
    fake_llm.default = fake_continuity()
    root = tmp_path / "repo"
    (root / "configs").mkdir(parents=True)
    (root / "prereg").mkdir()
    _git(root, "init", "-q")
    config = story_config(
        fake_llm.base_url,
        [CONTINUITY | {"params": {"repair_tries": 0}}],
        briefs={"split": "test", "ids": BRIEFS},
    )
    config["roles"]["critic"] = {"provider": "fake", "model": "fake-model", "params": {}}
    config["stories"]["protocol"] = "../prereg/stage2.json"
    (root / "configs" / "stage2.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    (root / "configs" / "judges.yaml").write_text("name: judges\n", encoding="utf-8")
    _write_protocol(root, _protocol(root))
    _commit(root)
    return root


def _write_protocol(repo: Path, protocol: dict[str, Any]) -> None:
    (repo / "prereg" / "stage2.json").write_text(json.dumps(protocol), encoding="utf-8")


def _run(repo: Path) -> int:
    config = str(repo / "configs" / "stage2.yaml")
    return main(["run", config, "--runs-dir", str(repo / "runs")])


def test_a_committed_protocol_lets_a_dev_only_pipeline_write_held_out_briefs(repo: Path) -> None:
    assert _run(repo) == 0

    [run_dir] = (repo / "runs").iterdir()
    assert sorted(record["brief"] for record in stories(run_dir)) == BRIEFS


def test_a_config_changed_after_registering_is_refused(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = repo / "configs" / "stage2.yaml"
    config.write_text(config.read_text(encoding="utf-8") + "# edited\n", encoding="utf-8")
    _commit(repo, "edit")

    assert _run(repo) == 2
    assert "does not match the checksum" in capsys.readouterr().err


def test_an_uncommitted_protocol_is_refused(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write_protocol(repo, _protocol(repo, registered="2026-12-01"))

    assert _run(repo) == 2
    assert "uncommitted changes" in capsys.readouterr().err


def test_a_protocol_naming_other_briefs_is_refused(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_protocol(repo, _protocol(repo, briefs=["brief-15", "brief-17"]))
    _commit(repo, "other briefs")

    assert _run(repo) == 2
    assert "differ from the protocol's" in capsys.readouterr().err


def test_without_a_protocol_a_dev_only_pipeline_still_refuses_held_out_briefs(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = repo / "configs" / "stage2.yaml"
    data = yaml.safe_load(config.read_text(encoding="utf-8"))
    del data["stories"]["protocol"]
    config.write_text(yaml.safe_dump(data), encoding="utf-8")

    assert _run(repo) == 2
    assert "may run only on dev briefs" in capsys.readouterr().err


def _judged_batch(repo: Path, winners: list[str]) -> Path:
    """A two-pair batch whose judge prefers the named condition in both orders."""
    batches = repo / "batches"
    batch = batches / "stage2"
    pairs = [
        SealedPair(
            brief=brief,
            repetition=0,
            a=StorySource(run="r", condition="continuity", story="a.md"),
            b=StorySource(run="r", condition="layered", story="b.md"),
        )
        for brief in BRIEFS
    ]
    key = Key(
        created_at="2026-11-30T00:00:00+00:00",
        seed=5,
        sources=[pairs[0].a, pairs[0].b],
        pairs=pairs,
    )
    write_batch(batch, View(pairs=[ShownPair(a="x", b="y")] * 2), key)
    records = [
        JudgeRecord(
            judge="openai/judge",
            family="openai",
            mode="pairwise",
            pair=number,
            order=order,
            preferred="B" if winner == "layered" else "A",
            strength=2,
        )
        for number, winner in enumerate(winners, 1)
        for order in ("AB", "BA")
    ]
    (batch / "judges").mkdir()
    (batch / "judges" / "run.jsonl").write_text(
        "".join(record.model_dump_json() + "\n" for record in records), encoding="utf-8"
    )
    return batches


@pytest.mark.parametrize(
    ("winners", "code"), [(["layered", "layered"], 0), (["layered", "continuity"], 1)]
)
def test_the_protocols_rule_decides_the_comparison(
    repo: Path, winners: list[str], code: int
) -> None:
    batches = _judged_batch(repo, winners)
    protocol = repo / "prereg" / "stage2.json"

    args = ["review", "compare", "stage2", "--batches-dir", str(batches)]
    assert main([*args, "--protocol", str(protocol)]) == code

    result = json.loads((batches / "stage2" / "compare-review-result.json").read_text("utf-8"))
    assert result["passed"] is (code == 0)
    assert result["protocol"] == "stage2-test"


def test_a_changed_judge_config_cannot_decide_the_comparison(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    batches = _judged_batch(repo, ["layered", "layered"])
    (repo / "configs" / "judges.yaml").write_text("name: other\n", encoding="utf-8")
    protocol = repo / "prereg" / "stage2.json"

    args = ["review", "compare", "stage2", "--batches-dir", str(batches)]
    assert main([*args, "--protocol", str(protocol)]) == 2

    assert "does not match the registered checksum" in capsys.readouterr().err
