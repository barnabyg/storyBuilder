"""The draft blueprint format and the agreement measure of the format study (issue 118)."""

from typing import Any

import pytest
from pydantic import ValidationError

from nde.blueprints import draft
from nde.blueprints.study import report

PARAGRAPHS = ["word " * 10] * 10  # ten paragraphs of ten words: paragraph n is at (n-1)*100


def definition(**changes: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "central_question": {
            "question": "Will she get home?",
            "holder": "Ann",
            "kind": "goal",
            "opposition": "nature",
            "raised_paragraph": 2,
            "answered_paragraph": 10,
        },
        "ending": {
            "answered": True,
            "outcome": "not_wanted",
            "late_recast": True,
            "self_caused": False,
            "defeats_intent": False,
        },
        "turns": [
            {
                "paragraph": 6,
                "kind": "relationship",
                "better": True,
                "size": 3,
                "main": True,
                "summary": "They make peace.",
            }
        ],
        "twist_paragraph": 10,
        "climax_paragraph": 9,
        "scenes": [
            {"first_paragraph": 1, "function": "setup", "tension_start": 1, "tension_end": 2},
            {"first_paragraph": 4, "function": "turn", "tension_start": 2, "tension_end": 3},
            {"first_paragraph": 9, "function": "climax", "tension_start": 3, "tension_end": 4},
        ],
        "characters": [{"name": "Ann", "role": "protagonist", "first_paragraph": 1}],
        "key_reveals": [
            {"fact": "The wolves come.", "learner": "reader", "paragraph": 10, "withheld": True}
        ],
        "payoffs": [{"detail": "a horn", "planted_paragraph": 2, "payoff_paragraph": 9}],
        "viewpoint": "close_third",
        "protagonist_changes": True,
    }
    data.update(changes)
    return data


def reading(**changes: Any) -> draft.Reading:
    model = draft.bounded(len(PARAGRAPHS)).model_validate(definition(**changes))
    return draft.read_draft(model, PARAGRAPHS)


def test_a_late_recast_from_outside_is_a_twist_and_one_brought_on_is_not() -> None:
    answers = draft.EndingAnswers.model_validate(definition()["ending"])
    assert draft.ending_code(answers) == "ET"
    assert draft.ending_code(answers.model_copy(update={"self_caused": True})) == "EX"
    assert (
        draft.ending_code(answers.model_copy(update={"late_recast": False, "defeats_intent": True}))
        == "EI"
    )
    assert draft.ending_code(answers.model_copy(update={"answered": False})) == "EO"


def test_the_schema_needs_one_main_turn_apart_from_the_twist_and_real_paragraphs() -> None:
    schema = draft.bounded(len(PARAGRAPHS))
    turn = definition()["turns"][0]
    with pytest.raises(ValidationError, match="exactly one turn"):
        schema.model_validate(definition(turns=[turn, turn]))
    with pytest.raises(ValidationError, match="never also the main turn"):
        schema.model_validate(definition(twist_paragraph=6))
    with pytest.raises(ValidationError, match="do not exist"):
        schema.model_validate(definition(climax_paragraph=11))


def test_identical_readings_agree_on_every_field() -> None:
    fields = draft.agreement(reading(), reading())
    assert fields["ending: late_recast"] == 1.0
    assert all(value == 1.0 for value in fields.values())


def test_readings_differ_where_their_fields_do() -> None:
    other = reading(
        climax_paragraph=10,
        twist_paragraph=None,
        scenes=[
            {"first_paragraph": 1, "function": "setup", "tension_start": 1, "tension_end": 2},
            {"first_paragraph": 4, "function": "rising", "tension_start": 2, "tension_end": 3},
            {"first_paragraph": 9, "function": "climax", "tension_start": 3, "tension_end": 4},
        ],
        key_reveals=[],
    )
    fields = draft.agreement(reading(), other)
    assert fields["scene breaks"] == 1.0
    assert fields["scene roles (six)"] == pytest.approx(2 / 3)
    assert fields["climax"] == 1.0  # 800 and 900 are within 100
    assert fields["twist"] == 0.0
    assert fields["key reveals"] == 0.0  # one has a reveal the other lacks, both ways


def test_the_report_averages_each_pair_over_shared_stories() -> None:
    sets = {"a": {"s1": reading(), "s2": reading()}, "b": {"s1": reading(twist_paragraph=None)}}
    text = report(sets, [("a", "b")])
    assert "| a / b (1) |" in text
    assert "| twist | 0% |" in text
    assert "| s2 | ET; 3 scenes, 1 reveals, 1 details |  |" in text


def test_draft_two_tells_a_twist_from_an_epiphany() -> None:
    ending = {
        "answered": True,
        "outcome": "not_wanted",
        "late_reveal": False,
        "realisation": True,
        "self_caused": False,
        "defeats_intent": True,
    }
    model = draft.bounded(len(PARAGRAPHS), 2).model_validate(definition(ending=ending))
    assert isinstance(model, draft.DraftDefinitionV2)
    assert draft.ending_code(model.ending) == "EE"
    twist = model.ending.model_copy(update={"late_reveal": True})
    assert draft.ending_code(twist) == "ET"
    with pytest.raises(ValidationError):
        draft.bounded(len(PARAGRAPHS), 2).model_validate(definition())  # draft 1's ending
    found = draft.read_draft(model, PARAGRAPHS).answers
    assert found is not None
    assert found["realisation"] == "True"


def test_meaning_notes_name_kinds_and_scenes_but_no_content() -> None:
    model = draft.bounded(len(PARAGRAPHS)).model_validate(definition())
    lines = draft.meaning_lines(model, PARAGRAPHS, lambda at: 1 + at // 400)
    text = "\n".join(lines)
    assert lines[0].startswith("The central question is a goal question")
    assert "raised at 10% (scene 1) and answered at 90% (scene 3)" in lines[0]
    assert "makes the earlier events read differently" in lines[1]
    assert "A turn at 50% (scene 2): how the characters stand" in lines[2]
    assert "this is the main turn" in lines[2]
    assert "Ann" not in text
    assert "home" not in text
