import json
import shutil
from pathlib import Path

import httpx
import pytest

from nde.blueprints import creative_review as review
from nde.blueprints.brief_local import MODEL, save


def draw(root: Path, index: int, *, theme: str = "duty", guided: bool = False) -> Path:
    folder = root / f"origin-{index}"
    private = folder / "private"
    private.mkdir(parents=True)
    (folder / "dev").mkdir()
    brief_id = f"brief-{index:02d}"
    save(
        folder / "dev" / f"{brief_id}.yaml",
        {
            "id": brief_id,
            "split": "dev",
            "genre": "drama",
            "premise": f"story number {index}",
            "protagonist": {"name": "Sam", "description": "a sailor"},
            "central_conflict": "stay or leave",
            "themes": [theme],
            "ending_constraint": {"kind": "open", "detail": "leave the outcome uncertain"},
        },
    )
    save(
        private / "input.json",
        {
            "seed": {"genre": "drama", "theme": theme, "setting": "island"},
            "method": "direct" if guided else "seed",
            "draw": index,
            "core": "sealed-core" if guided else None,
        },
    )
    save(private / "outline.json", "sealed-outline")
    return folder


def vote(label: str) -> review.Vote:
    return review.Vote.model_validate(
        {**dict.fromkeys(review.Vote.model_fields, "because"), "preferred": label}
    )


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        ("A", "B", "A"),
        ("B", "A", "B"),
        ("tie", "tie", "tie"),
        ("B", "B", "disagreement"),
        ("tie", "B", "disagreement"),
        ("A", "tie", "disagreement"),
    ],
)
def test_restore_packet_labels(first: str, second: str, expected: str) -> None:
    assert review.aggregate(vote(first), vote(second)) == expected


@pytest.mark.parametrize("invalid", [True, False])
def test_two_calls_and_private_recovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, invalid: bool
) -> None:
    labels = iter(["A", "B"])

    def post(url: str, **kwargs: object) -> httpx.Response:
        assert url == "http://127.0.0.1:5001/v1/chat/completions"
        assert kwargs["trust_env"] is False
        label = next(labels)
        answer = vote(label).model_dump()
        if invalid and label == "A":
            answer.pop("originality")
        message = {"reasoning_content": "checked", "content": json.dumps(answer)}
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "model": MODEL,
                "choices": [{"finish_reason": "stop", "message": message}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 2},
            },
        )

    def swap(_limit: int) -> int:
        return 1

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(review.secrets, "randbelow", swap)
    output = tmp_path / "review"
    review.compare(draw(tmp_path, 1), draw(tmp_path, 2, guided=True), output)
    private = output / "private"
    key = json.loads((private / "key.json").read_text())
    assert key["A"]["id"] == "brief-02"
    assert key["B"]["inputs"]["method"] == "seed"
    public = (output / "pair.txt").read_text(encoding="utf-8")
    assert "Theme: duty" in public
    assert public.index("story number 2") < public.index("story number 1")
    for order in ("forward", "reverse"):
        record = json.loads((private / f"creative-{order}-v1.json").read_text(encoding="utf-8"))
        assert record["request"]["reasoning_effort"] == "xhigh"
        assert record["cost_usd"] == 0
        assert record["retries"] == 0
        prompt = record["request"]["messages"][0]["content"]
        for marker in ("origin-", "brief-0", "sealed-", "direct", "split", "draw"):
            assert marker not in public
            assert marker not in prompt
        assert (prompt.index("story number 2") < prompt.index("story number 1")) == (
            order == "forward"
        )
    result = json.loads((private / "result.json").read_text())
    assert result["orders"]["reverse"]["preferred"] == "B"
    if invalid:
        assert result["outcome"] == "missing"
        assert result["winner_id"] is None
        assert "originality" in result["errors"]["forward"]
    else:
        assert result["outcome"] == "A"
        assert result["winner_id"] == key["A"]["id"]


def test_export_two_baselines_without_judging(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unexpected(*_args: object, **_kwargs: object) -> None:
        pytest.fail("export must be offline")

    monkeypatch.setattr(httpx, "post", unexpected)
    left, right = draw(tmp_path, 1), draw(tmp_path, 2)
    existing = tmp_path / "existing"
    existing.mkdir()
    (existing / "pair.txt").write_text("original packet")
    with pytest.raises(FileExistsError):
        review.compare(left, right, existing, export_only=True)
    assert (existing / "pair.txt").read_text() == "original packet"
    output = tmp_path / "owner"
    assert review.compare(left, right, output, export_only=True) == "exported"
    assert (output / "pair.txt").is_file()
    assert (output / "private/key.json").is_file()
    with pytest.raises(FileExistsError):
        review.compare(left, right, output, export_only=True)
    with pytest.raises(ValueError, match="distinct"):
        review.compare(left, left, tmp_path / "duplicate")
    with pytest.raises(ValueError, match="same creative seed"):
        review.compare(left, draw(tmp_path, 3, theme="love"), tmp_path / "mismatch")


def test_development_allows_no_difference_and_resumes_one_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []

    def post(url: str, **kwargs: object) -> httpx.Response:
        calls.append(str(kwargs["json"]))
        answer = {
            **vote("tie").model_dump(),
            "strength": "none",
            "plausibility": "both",
            "unnecessary_complexity": "neither",
        }
        message = {"reasoning_content": "checked", "content": json.dumps(answer)}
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
    a, b = draw(tmp_path, 1), draw(tmp_path, 2)
    full, partial = tmp_path / "full", tmp_path / "partial"
    assert review.compare(a, b, full, version=3) == "tie"
    assert "no meaningful difference" in (full / "pair.txt").read_text().lower()
    (partial / "private").mkdir(parents=True)
    for name in ("key.json", "creative-forward-v3.json"):
        shutil.copyfile(full / "private" / name, partial / "private" / name)
    assert review.compare(a, b, partial, version=3) == "tie"
    assert calls == [calls[0], calls[1], calls[1]]
    result = json.loads((partial / "private/result.json").read_bytes())
    assert result["orders"]["forward"]["strength"] == "none"
