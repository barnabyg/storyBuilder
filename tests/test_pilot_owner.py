import itertools
import json
from collections import Counter
from pathlib import Path

import pytest

from nde.blueprints.brief_local import save
from nde.blueprints.pilot_owner import answer, compare, decide, prepare
from nde.briefs import load_briefs


@pytest.fixture
def pilot(tmp_path: Path) -> Path:
    methods = ("seed", "direct", "backwards")
    brief = load_briefs(Path(__file__).resolve().parents[1] / "benchmark", ("dev",))[
        "brief-01"
    ].model_dump(mode="json")
    pairs: list[dict[str, str]] = []
    for seed, core in itertools.product(("spring", "winter"), ("sealed-one", "sealed-two")):
        for index, method in enumerate(methods, 1):
            path = tmp_path / seed / core / method / f"brief-{index:02d}"
            (path / "private").mkdir(parents=True)
            (path / "dev").mkdir()
            save(
                path / "private/input.json",
                {"seed": {"genre": "drama", "theme": "love", "setting": seed}, "method": method},
            )
            save(
                path / "dev" / f"{path.name}.yaml",
                {**brief, "id": path.name, "premise": f"Story {index}"},
            )
        for left, right in itertools.combinations(methods, 2):
            pairs.append(
                {
                    "seed": seed,
                    "core": core,
                    "left": left,
                    "right": right,
                    "preference": right if seed == "spring" else "disagreement",
                    "coherence": "tie",
                }
            )
    save(tmp_path / "report.json", {"pairs": pairs})
    return tmp_path


def test_balanced_sealed_packets(pilot: Path) -> None:
    prepare(pilot)
    owner = pilot / "owner"
    key = json.loads((owner / "private/key.json").read_bytes())
    assert len(key) == 6
    for field, target in (("seed", 3), ("core", 3), ("A", 2), ("B", 2)):
        assert set(Counter(row[field] for row in key).values()) == {target}
    assert len({(row["A"], row["B"]) for row in key}) == 6
    assert any(row["preference"] == "disagreement" for row in key)
    for number in range(1, 7):
        text = (owner / f"{number}.txt").read_text(encoding="utf-8")
        assert "Which story" in text
        assert "sealed-" not in text
        assert "disagreement" not in text
        assert "brief-" not in text
    with pytest.raises(FileExistsError):
        prepare(pilot)


def test_development_never_forces_a_choice_or_reason(pilot: Path) -> None:
    save(pilot / "design.json", {"version": 3})
    prepare(pilot)
    assert "no meaningful difference" in (pilot / "owner/1.txt").read_text().lower()
    answer(pilot, 1, "tie", "")
    answer(pilot, 2, "A", "Only just", strength="slight")
    answer(pilot, 3, "B", "", strength="clear")
    for number in range(4, 13):
        answer(pilot, number, "unknown", "")
    rows = compare(pilot)
    assert [row["blind_strength"] for row in rows[:6]] == [
        "none",
        "slight",
        "clear",
        "unknown",
        "unknown",
        "unknown",
    ]


def test_corrections_unknowns_and_decision(pilot: Path) -> None:
    prepare(pilot)
    answer(pilot, 1, "A", "I liked A.")
    answer(pilot, 1, "unknown", "Actually, I'm unsure.")
    with pytest.raises(ValueError, match="pending"):
        compare(pilot)
    with pytest.raises(ValueError, match="disclosure"):
        decide(pilot, "scale", "Go ahead")
    for number in range(2, 7):
        answer(pilot, number, "B", "B")
    result = compare(pilot)
    assert result[0]["agreement"] == "unknown"
    assert result[1]["owner"] == result[1]["B"]
    assert any(row["agreement"] == "unsettled" for row in result[1:])
    decide(pilot, "revise", "Try again")
    answer(pilot, 1, "tie", "Equal on reflection")
    events = [
        json.loads(line)
        for line in (pilot / "owner/private/history.jsonl").read_bytes().splitlines()
    ]
    assert [r["words"] for r in events[:2]] == ["I liked A.", "Actually, I'm unsure."]
    assert events[-2]["decision"] == "revise"
    assert not events[-1]["blind"]
    assert compare(pilot)[0]["blind_owner"] == "unknown"
    assert compare(pilot)[0]["owner"] == "tie"


def test_modified_packet_cannot_be_scored(pilot: Path) -> None:
    prepare(pilot)
    (pilot / "owner/1.txt").write_text("changed")
    with pytest.raises(ValueError, match="changed"):
        answer(pilot, 1, "A", "A")
