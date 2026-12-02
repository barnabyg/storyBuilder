"""The turns check: an AI judge reads a story and says which big turns it has.

Added 2 December 2026 for issue 118. Across three versions of decoding, no decoded
story's encoding had both the blueprint's mid-story main reversal and its twist ending.
The encoder maps a whole structure at once and is never told what each ending means; the
writer is. This check asks the judge only about the turns, with the ending meanings, so
it can show whether the stories lack the two turns or the encoder misses them.

The judge is the same model as the encoder, with a different prompt and more reasoning,
so it is a second reading, not an independent one.
"""

from collections.abc import Callable, Sequence
from typing import Any, Literal, cast

from pydantic import BaseModel, Field, create_model, model_validator

from nde.blueprints import codebook as cb
from nde.patterns.structure import Ending, Positions

# Fixed before the first check (2 December 2026). A story has both turns when its ending
# is a twist and its mid-story reversal comes at least this far, in thousandths, before
# the ending's answer.
TURN_GAP = 150
# The verdict, from how many of the decoded stories have both turns.
WRITER_LIMIT = 2  # at most this many: the stories lack the two turns
ENCODER_LIMIT = 6  # at least this many: the encoder misses them


class Turns(BaseModel):
    reversal_paragraph: int | None
    reversal: str
    central_question: str = Field(min_length=1)
    ending: Ending
    ending_paragraph: int
    ending_reason: str = Field(min_length=1)
    biggest_turn: Literal["reversal", "ending", "neither"]


def bounded(paragraphs: int) -> type[Turns]:
    """`Turns`, rejecting paragraphs the story does not have."""

    def check(turns: Turns) -> Turns:
        cited = [turns.ending_paragraph]
        cited += [] if turns.reversal_paragraph is None else [turns.reversal_paragraph]
        bad = sorted({n for n in cited if not 1 <= n <= paragraphs})
        if bad:
            raise ValueError(f"paragraphs {bad} do not exist; the story has 1 to {paragraphs}")
        return turns

    validator = cast("Callable[..., Any]", model_validator(mode="after")(check))
    return create_model("Turns", __base__=Turns, __validators__={"_paragraphs_exist": validator})


class Reading(BaseModel):
    """One story's turns, placed in thousandths, beside what the encoder found."""

    story: str
    reversal_at: int | None
    ending_at: int
    ending: str
    biggest_turn: str
    encoded_ending: str | None
    encoded_reversal: int | None

    @property
    def both(self) -> bool:
        return (
            self.ending == cb.ENDINGS["twist"]
            and self.reversal_at is not None
            and self.ending_at - self.reversal_at >= TURN_GAP
        )


def reading(
    story: str,
    turns: Turns,
    paragraphs: Sequence[str],
    encoded: tuple[str, int | None] | None,
) -> Reading:
    positions = Positions(paragraphs)

    def at(paragraph: int) -> int:
        return round(cb.SCALE * positions.at(paragraph))

    return Reading(
        story=story,
        reversal_at=None if turns.reversal_paragraph is None else at(turns.reversal_paragraph),
        ending_at=at(turns.ending_paragraph),
        ending=cb.ENDINGS[turns.ending],
        biggest_turn=turns.biggest_turn,
        encoded_ending=None if encoded is None else encoded[0],
        encoded_reversal=None if encoded is None else encoded[1],
    )


def verdict(decoded: Sequence[Reading]) -> str:
    both = sum(r.both for r in decoded)
    if both <= WRITER_LIMIT:
        return f"{both} of {len(decoded)} decoded stories have both turns: the stories lack them."
    if both >= ENCODER_LIMIT:
        return f"{both} of {len(decoded)} decoded stories have both turns: the encoder misses them."
    return f"{both} of {len(decoded)} decoded stories have both turns: unclear."


def _cell(value: object) -> str:
    return "none" if value is None else str(value)


def report(readings: Sequence[Reading], source: Reading | None) -> str:
    lines = [
        "# Turns check",
        "",
        f"Both turns: a twist ending, with a mid-story reversal at least {TURN_GAP} "
        "thousandths before the ending's answer. Positions in thousandths.",
        "",
        "| Story | Reversal | Ending | Ending at | Biggest turn | Both turns | "
        "Encoded ending | Encoded reversal |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in [*readings, *([] if source is None else [source])]:
        lines.append(
            f"| {r.story} | {_cell(r.reversal_at)} | {r.ending} | {r.ending_at} | "
            f"{r.biggest_turn} | {'yes' if r.both else 'no'} | {_cell(r.encoded_ending)} | "
            f"{_cell(r.encoded_reversal)} |"
        )
    lines += ["", verdict(readings)]
    if source is not None and not source.both:
        lines.append("The judge did not find both turns in the source, so this is inconclusive.")
    return "\n".join(lines) + "\n"
