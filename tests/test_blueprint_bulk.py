"""Exercise the public bulk command with the real schema, storage and repair loop."""

import hashlib
import json
import multiprocessing
import time
from pathlib import Path

import pytest
import yaml

from nde.blueprints.bulk import deadline
from nde.blueprints.discovery_report import load
from nde.blueprints.study import readings
from nde.cli import main
from nde.llm.client import ChatRequest, ChatResult
from nde.llm.kobold import KoboldThinkingClient
from nde.patterns import define
from tests.conftest import REPO
from tests.test_blueprint_draft import definition

CONFIG = Path("config.yaml")
ROOT = Path("result")
COMMAND = ["blueprints", "draft-define", str(CONFIG), "--batch-seconds", "600"]


@pytest.fixture
def replies(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    raw = b"Title\n" + b"One paragraph.\n\n" * 10
    Path("pg1.txt").write_bytes(raw)
    stories = [
        {
            "id": name,
            "title": name,
            "author": "Author",
            "published": 1900,
            "kind": "fiction",
            "ebook": 1,
            "source": "fixture",
            "licence_basis": "fixture",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "start_line": 1,
            "end_line": 22,
        }
        for name in ("first", "second")
    ]
    Path("manifest.yaml").write_text(yaml.safe_dump({"stories": stories}), encoding="utf-8")
    config = define.load(REPO / "configs/local/draft2-xhigh.yaml").config.model_dump(mode="json")
    config.update(
        prompts_dir=str(REPO / "prompts"),
        manifest="manifest.yaml",
        raw_dir=".",
        out_dir=str(ROOT),
        max_repairs=1,
    )
    CONFIG.write_text(yaml.safe_dump(config), encoding="utf-8")
    answers: list[str] = []

    def chat(_self: KoboldThinkingClient, request: ChatRequest) -> ChatResult:
        return ChatResult(answers.pop(0), request.model, 10, 20, "stop", 0.1)

    monkeypatch.setattr(KoboldThinkingClient, "chat", chat)
    return answers


def valid() -> str:
    return json.dumps(
        definition(
            ending={
                "answered": True,
                "outcome": "not_wanted",
                "late_reveal": True,
                "realisation": False,
                "self_caused": False,
                "defeats_intent": False,
            }
        )
    )


@pytest.mark.parametrize("field", ["prompt_sha256", "schema_sha256", "sources"])
def test_replay_checks_current_inputs_before_receipts(replies: list[str], field: str) -> None:
    replies.extend([valid(), valid()])
    assert main(COMMAND) == 0
    header = ROOT / "batch.json"
    saved = json.loads(header.read_bytes())
    saved[field] = "different"
    header.write_text(json.dumps(saved), encoding="utf-8")
    with pytest.raises(ValueError, match=field):
        load(str(CONFIG.resolve()), local=True)


def test_invalid_output_is_bounded_and_retried_only_on_resume(
    replies: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    replies.extend(["{}", "{}", "{}", valid()])
    assert main(COMMAND) == 1
    progress = capsys.readouterr().out
    assert "repairs 1" in progress
    assert "1 failed" in progress
    assert "ETA" in progress
    assert not (ROOT / "first").exists()
    saved = ROOT / "second/definition.json"
    before = saved.read_bytes()
    replies.append(valid())
    assert main(COMMAND) == 0
    assert main(COMMAND) == 0
    assert saved.read_bytes() == before
    assert set(readings(CONFIG)) == {"first", "second"}
    assert not replies


def test_interrupt_before_publish_preserves_previous_story(
    replies: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    replies.extend([valid(), valid(), valid()])
    assert main([*COMMAND, "--max-new", "1"]) == 0
    original = Path.rename

    def interrupt(path: Path, target: Path) -> Path:
        if target.name == "second":
            raise KeyboardInterrupt
        return original(path, target)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "rename", interrupt)
        with pytest.raises(KeyboardInterrupt):
            main(COMMAND)
    assert set(readings(CONFIG)) == {"first"}
    assert main(COMMAND) == 0
    assert set(readings(CONFIG)) == {"first", "second"}
    assert not replies


def test_mismatch_and_tampering_refused_before_more_calls(
    replies: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    replies.append(valid())
    assert main([*COMMAND, "--max-new", "1"]) == 0
    with monkeypatch.context() as patch:
        patch.setenv("NDE_LOCAL_BASE_URL", "http://changed.invalid")
        assert main(COMMAND) == 2
    assert main(COMMAND[:3]) == 2
    saved = ROOT / "first/definition.json"
    saved.write_bytes(b"{}")
    assert main(COMMAND) == 2
    assert saved.read_bytes() == b"{}"


def _blocked_call() -> None:
    with deadline(1):
        time.sleep(300)


def test_hard_deadline_interrupts_a_blocked_call() -> None:
    process = multiprocessing.get_context("spawn").Process(target=_blocked_call)
    process.start()
    try:
        process.join(timeout=90)
        assert process.exitcode == 124
    finally:
        if process.is_alive():
            process.kill()
            process.join(timeout=30)
        process.close()


@pytest.mark.usefixtures("replies")
def test_wrong_served_model_cannot_enter_batch(monkeypatch: pytest.MonkeyPatch) -> None:
    def chat(_self: KoboldThinkingClient, _request: ChatRequest) -> ChatResult:
        return ChatResult(valid(), "other-model", 10, 20, "stop", 0.1)

    monkeypatch.setattr(KoboldThinkingClient, "chat", chat)
    assert main(COMMAND) == 2
    assert not (ROOT / "first").exists()


def test_rejects_legacy_directory_and_changed_source(replies: list[str]) -> None:
    legacy = Path("legacy")
    legacy.mkdir()
    (legacy / "notes").touch()
    assert main([*COMMAND, "--out", str(legacy)]) == 2
    replies.append(valid())
    assert main([*COMMAND, "--max-new", "1"]) == 0
    Path("pg1.txt").write_bytes(b"changed")
    assert main(COMMAND) == 2
