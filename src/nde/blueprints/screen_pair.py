"""Screen two saved draws without exposing their methods, identifiers or notes."""

import argparse
from pathlib import Path

from nde.blueprints.brief_local import Local, save
from nde.blueprints.brief_screen import screen
from nde.blueprints.construct import Draft, Outline
from nde.briefs import load_briefs
from nde.schema.brief import BriefContent


def anonymous(folder: Path) -> str:
    (brief,) = load_briefs(folder).values()
    content = BriefContent.model_validate(brief.model_dump(exclude={"id", "split"}))
    outline = Outline.model_validate_json((folder / "private/outline.json").read_bytes())
    return Draft(brief=content, outline=outline).model_dump_json()


def compare(left: Path, right: Path, output: Path) -> None:
    output.mkdir(parents=True)
    save(output / "pair.json", {"left": left.name, "right": right.name})
    result = screen(anonymous(left), anonymous(right), Local(output, 2400, judge=True).ask)
    save(output / "result.json", result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("left", "right", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    compare(args.left, args.right, args.output)


if __name__ == "__main__":
    main()
