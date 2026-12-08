import hashlib
import json
import shutil
from pathlib import Path

import httpx
import pytest
import yaml

from nde.cli import main
from nde.patterns import discovery
from nde.patterns.sources import PatternManifest, SourceError, read_manifest
from tests.conftest import REPO
from tests.test_patterns import manifest_file


def test_discovery_is_a_draft_manifest_with_the_comparison_texts_and_no_reserved_stories() -> None:
    manifest = read_manifest(REPO / discovery.MANIFEST)
    rows = {s.id: s for s in manifest.stories}
    assert len(rows) == 50
    assert len(discovery.reviews(REPO / discovery.REVIEW, manifest)) == 50
    for original in read_manifest(REPO / "data/manifest.format-study.yaml").stories:
        assert rows[original.id].model_copy(update={"source": original.source}) == original
    reserved = read_manifest(REPO / "data/manifest.format-holdout.yaml")
    assert rows.keys().isdisjoint(s.id for s in reserved.stories)
    gold = yaml.safe_load(
        (REPO / "data/manifest.gschema-20261027.yaml").read_text(encoding="utf-8")
    )
    assert {s.author for s in rows.values()}.isdisjoint(s["author"] for s in gold["stories"])


def _review(text: str) -> discovery.Review:
    return discovery.Review(
        edition="fixture",
        translator="English original",
        selection="fixture",
        text_sha256=hashlib.sha256(text.encode()).hexdigest(),
    )


def test_missing_review_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "review.yaml"
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(SourceError, match="IDs"):
        discovery.reviews(path, read_manifest(manifest_file(tmp_path)))


@pytest.mark.parametrize("version", ["2", "3"])
def test_prepare_cli_checks_numbered_text_and_schema_without_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str
) -> None:
    shutil.copytree(REPO / "prompts", tmp_path / "prompts")
    manifest = manifest_file(tmp_path)
    review = tmp_path / "review.yaml"
    text = "First line of the first paragraph.\n\nSecond one."
    review.write_text(yaml.safe_dump({"tiny": _review(text).model_dump()}), encoding="utf-8")
    report = tmp_path / "report.json"
    prompts: list[str] = []

    def send(_client: httpx.Client, request: httpx.Request, **_kwargs: object) -> httpx.Response:
        if request.method == "GET":
            assert request.url.path == "/api/extra/true_max_context_length"
            value = 65536
        else:
            assert request.url.path == "/api/extra/tokencount"
            prompts.append(json.loads(request.content)["prompt"])
            value = 100
        return httpx.Response(200, json={"value": value}, request=request)

    monkeypatch.setattr(httpx.Client, "send", send)
    assert (
        main(
            [
                "patterns",
                "prepare-discovery",
                "--draft-version",
                version,
                "--manifest",
                str(manifest),
                "--review",
                str(review),
                "--raw-dir",
                str(tmp_path / "raw"),
                "--report",
                str(report),
            ]
        )
        == 0
    )
    assert "JSON Schema" in prompts[-1]
    assert ("confirmation_paragraph" in prompts[-1]) == (version == "3")
    assert "First line of the first paragraph." in prompts[-1]
    [row] = json.loads(report.read_text(encoding="utf-8"))["stories"]
    assert row["prompt_tokens"] == len(prompts) * 132
    assert row["paragraphs"] == 2
    assert row["exclusions"] == []


def test_audit_reports_every_exclusion_and_keeps_valid_stories(tmp_path: Path) -> None:
    shutil.copytree(REPO / "prompts", tmp_path / "prompts")
    [first] = read_manifest(manifest_file(tmp_path)).stories
    raw = tmp_path / "raw"
    original = "First line of the first paragraph.\n\nSecond one."
    bodies = {
        "duplicate": original.upper().replace(".", "!"),
        "broken": "A different story begins here.\n\n[Illustration: map] and then",
        "long": "A long story.",
    }
    stories = [first]
    reviews = {first.id: _review(original)}
    for i, (name, body) in enumerate(bodies.items(), start=10):
        data = f"TITLE\n{body}\n".encode()
        (raw / f"pg{i}.txt").write_bytes(data)
        stories.append(
            first.model_copy(
                update={
                    "id": name,
                    "ebook": i,
                    "start_line": 1,
                    "end_line": len(data.splitlines()) + 1,
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            )
        )
        reviews[name] = _review(body if name != "broken" else original)

    def respond(request: httpx.Request) -> httpx.Response:
        count = (
            30_000
            if request.method == "GET"
            else (7000 if b"A long story." in request.content else 100)
        )
        return httpx.Response(200, json={"value": count})

    report = tmp_path / "report.json"
    with httpx.Client(
        base_url="http://localhost", transport=httpx.MockTransport(respond)
    ) as client:
        assert (
            discovery.audit(
                PatternManifest(stories=stories),
                reviews,
                raw,
                client,
                discovery.Screening(report, 2),
            )
            == 1
        )
    ok, duplicate, broken, long = json.loads(report.read_text(encoding="utf-8"))["stories"]
    assert not ok["exclusions"]
    assert duplicate["exclusions"] == ["duplicate of tiny"]
    assert len(broken["exclusions"]) == 3
    assert "insufficient context" in long["exclusions"][0]
