"""Check the exact structural input available to either blueprint construction method."""

from pathlib import Path

import pytest

from nde.blueprints.blueprint import BlueprintError
from nde.blueprints.brief_core import load_core, marker_ids

CORES = Path(__file__).resolve().parents[1] / "data/blueprints/core"


def test_only_structure_survives_source_metadata_changes(tmp_path: Path) -> None:
    path = tmp_path / "private-title.sbf"
    path.write_text(
        "SBF1 W1985 V1 EH C0\nSRC private-author\nENC private prose and model\n"
        "SC 0-1000 SU 1>4 J0\nEN 0 P1\nCX 910\n",
        encoding="utf-8",
    )
    core = load_core(path)
    assert core == {
        "viewpoint": "first person",
        "ending": "as hoped: the central question is answered the way the protagonist hoped.",
        "protagonist_changes": False,
        "positions": "0 to 1000 by share of story length",
        "markers": {
            "M1": "0-1000 setup scene, tension 1 to 4 (0-4), time skipped before it: none",
            "M2": "0 first appearance of P1 (protagonist)",
            "M3": "910 climax",
        },
    }
    assert marker_ids(core) == ["M1", "M2", "M3"]


def test_free_text_in_marker_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "bad.sbf"
    path.write_text(
        "SBF1 W123 V1 EI C0\nSRC private\nENC model\nSC 0-1000 SU 1>4 J0\n"
        "EN 0 private-name\nCX 990\n",
        encoding="utf-8",
    )
    with pytest.raises(BlueprintError, match="not a blueprint"):
        load_core(path)


@pytest.mark.parametrize(
    ("name", "ending", "turn"),
    [
        ("cask-of-amontillado", "as hoped", "833 climax"),
        ("tell-tale-heart", "ironic", "990 climax"),
        ("desirees-baby", "twist", "980 withheld twist revealed to A1 (antagonist)"),
    ],
)
def test_full_and_saved_core_give_identical_input(name: str, ending: str, turn: str) -> None:
    core = load_core(CORES / f"{name}.sbf")
    assert core == load_core(CORES / "full" / f"{name}.sbf")
    assert str(core["ending"]).startswith(ending)
    assert turn in str(core["markers"])
