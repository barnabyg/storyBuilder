import hashlib
import json
import sys
from pathlib import Path

import httpx
import pytest
import yaml

from nde.blueprints import source_review as review
from nde.blueprints.brief_core import load_core
from nde.blueprints.brief_local import MODEL, save
from nde.blueprints.construct import Draft
from nde.patterns.sources import PatternManifest, SourceError, read_manifest

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "examples/source-review/festival.json"
CORE = ROOT / "data/blueprints/core/cask-of-amontillado.sbf"
SEED = {"genre": "drama", "theme": "pride", "setting": "festival"}


def draw(folder: Path, method: str) -> Path:
    proposal = Draft.model_validate_json(PROBE.read_bytes())
    private = folder / "private"
    private.mkdir(parents=True)
    dev = folder / "dev"
    dev.mkdir()
    save(dev / "brief-01.yaml", {"id": "brief-01", "split": "dev", **proposal.brief.model_dump()})
    save(private / "outline.json", proposal.outline.model_dump())
    metadata: dict[str, object] = {"seed": SEED, "method": method}
    if method != "seed":
        metadata["core"] = load_core(CORE)
        save(private / "source.json", {"sbf": CORE.read_text()})
        save(private / "construction.json", {"mapping": "sealed"})
    save(private / "input.json", metadata)
    return folder


@pytest.fixture
def corpus(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    source = next(
        s for s in read_manifest(ROOT / "data/manifest.patterns.yaml").stories if s.id == CORE.stem
    )
    raw = tmp_path / source.file_name
    data = b"Private heading\nAn original detail.\nUnrelated next story."
    raw.write_bytes(data)
    manifest = tmp_path / "manifest.yaml"
    entry = {
        **source.model_dump(),
        "start_line": 1,
        "end_line": 3,
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    manifest.write_text(yaml.safe_dump({"stories": [entry]}))
    monkeypatch.setattr(review, "DEFAULT_MANIFEST", manifest)
    monkeypatch.setattr(review, "DEFAULT_RAW_DIR", tmp_path)
    return raw


def verdict(severity: str = "none", *, uncertain: bool = False) -> dict[str, object]:
    clear = {
        "evidence": "Both feature pride but the causes differ.",
        "severity": "none",
        "uncertain": False,
    }
    return {
        "shared_structure": "A late reversal.",
        "characters": clear,
        "relationships": clear,
        "devices": clear,
        "revelations": clear,
        "event_sequence": {**clear, "severity": severity, "uncertain": uncertain},
    }


def responses(monkeypatch: pytest.MonkeyPatch, *answers: object) -> list[str]:
    pending = iter(answers)
    prompts: list[str] = []

    def post(url: str, **kwargs: object) -> httpx.Response:
        assert url == "http://127.0.0.1:5001/v1/chat/completions"
        body = json.loads(json.dumps(kwargs["json"]))
        assert body["reasoning_effort"] == "xhigh"
        prompts.append(body["messages"][0]["content"])
        message = {"reasoning_content": "private", "content": json.dumps(next(pending))}
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "model": MODEL,
                "usage": {"prompt_tokens": 1, "completion_tokens": 2},
                "choices": [{"finish_reason": "stop", "message": message}],
            },
        )

    monkeypatch.setattr(httpx, "post", post)
    return prompts


def test_same_source_blind_payload_and_private_key(
    corpus: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = corpus.parent
    guided = draw(root / "private-guided", "backwards")
    baseline = draw(root / "private-control", "seed")
    output = root / "review"
    prompts = responses(monkeypatch, verdict(), verdict(uncertain=True), verdict("strong"))
    fetched: list[str] = []

    def fetch(manifest: PatternManifest, raw_dir: Path) -> list[str]:
        assert raw_dir == root
        fetched.extend(source.id for source in manifest.stories)
        return []

    monkeypatch.setattr(review, "fetch", fetch)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "source_review",
            str(guided),
            str(baseline),
            str(output),
            "--fetch-source",
            "--probe",
            str(PROBE),
        ],
    )
    review.main()
    assert fetched == [CORE.stem]
    # Identical content in three different wrappers must yield identical judge inputs.
    assert len(prompts) == 3
    assert len(set(prompts)) == 1
    assert "An original detail." in prompts[0]
    assert "Rhea" in prompts[0]
    assert "Fifty years later" in prompts[0]
    for hidden in (
        "Unrelated next story",
        "private-guided",
        "private-control",
        "sealed",
        "backwards",
        "brief-01",
        "festival.json",
        CORE.stem,
    ):
        assert hidden not in prompts[0]
    key = json.loads((output / "key.json").read_bytes())
    assert key["candidates"] == {"1": str(guided), "2": str(baseline), "3": str(PROBE)}
    rows = json.loads((output / "result.json").read_bytes())["results"]
    assert rows["1"]["status"] == "no_concern_found"
    assert rows["2"]["status"] == "inspect"
    assert rows["2"]["inspect"] == ["event_sequence"]
    assert rows["3"]["assessment"]["event_sequence"]["severity"] == "strong"
    with pytest.raises(FileExistsError):
        review.review(guided, baseline, [], output)


def test_missing_assessment_is_never_a_clean_result(
    corpus: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = corpus.parent
    responses(monkeypatch, {}, verdict("possible"))
    output = root / "review"
    with pytest.raises(ValueError, match="Missing assessments"):
        review.review(draw(root / "guided", "direct"), draw(root / "baseline", "seed"), [], output)
    rows = json.loads((output / "result.json").read_bytes())["results"]
    assert rows["1"]["status"] == "failed"
    assert rows["2"]["status"] == "inspect"
    log = json.loads((output / "resemblance-1-v1.json").read_bytes())
    assert log["status"] == "failed"
    assert log["answer"] == "{}"


def test_reject_incompatible_inputs_before_judging(
    corpus: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = corpus.parent
    guided = draw(root / "guided", "direct")
    baseline = draw(root / "baseline", "seed")
    prompts = responses(monkeypatch)
    corpus.write_text("wrong edition")
    with pytest.raises(SourceError, match="SHA-256"):
        review.review(guided, baseline, [], root / "review")
    with pytest.raises(ValueError, match="seed-only"):
        review.paired(guided, guided)
    save(guided / "private/source.json", {"sbf": CORE.read_text().replace("CX 833", "CX 834")})
    with pytest.raises(ValueError, match="assigned core"):
        review.paired(guided, baseline)
    save(baseline / "private/input.json", {"method": "seed", "seed": {**SEED, "theme": "other"}})
    with pytest.raises(ValueError, match="creative seed"):
        review.paired(guided, baseline)
    assert not prompts
