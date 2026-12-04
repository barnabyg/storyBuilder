import pytest
from pydantic import BaseModel, ValidationError

from nde.blueprints.brief_screen import screen


@pytest.mark.parametrize(
    ("forward", "reverse", "expected"),
    [
        ("A", "B", "left"),
        ("B", "A", "right"),
        ("tie", "tie", "tie"),
        ("A", "A", "disagreement"),
        ("tie", "B", "disagreement"),
    ],
)
def test_orders_and_separate_knowledge_checks(forward: str, reverse: str, expected: str) -> None:
    calls: dict[str, str] = {}
    replies = iter(
        [
            {"preferred": forward, "reason": "first comparison"},
            {"preferred": reverse, "reason": "second comparison"},
            {"verdict": "leak", "evidence": "Jo acts before the letter arrives."},
            {"verdict": "uncertain", "evidence": "Delivery time is unclear."},
        ]
    )

    def ask(step: str, prompt: str, schema: type[BaseModel]) -> BaseModel:
        calls[step] = prompt
        return schema.model_validate(next(replies))

    result = screen("LEFT STORY", "RIGHT STORY", ask)
    first, second, left, right = calls.values()
    assert first.index("LEFT STORY") < first.index("RIGHT STORY")
    assert second.index("RIGHT STORY") < second.index("LEFT STORY")
    assert "LEFT STORY" in left
    assert "RIGHT STORY" not in left
    assert "RIGHT STORY" in right
    assert "LEFT STORY" not in right
    assert all("comparison" not in prompt for prompt in (left, right))
    assert result["coherence"] == expected
    assert result["left_as_a"] == {"preferred": forward, "reason": "first comparison"}
    assert result["right_as_a"] == {"preferred": reverse, "reason": "second comparison"}
    assert result["knowledge"] == {
        "left": {"verdict": "leak", "evidence": "Jo acts before the letter arrives."},
        "right": {"verdict": "uncertain", "evidence": "Delivery time is unclear."},
    }


def test_invalid_second_order_is_no_result() -> None:
    choices = iter(["A", "invalid"])

    def ask(_step: str, _prompt: str, schema: type[BaseModel]) -> BaseModel:
        return schema.model_validate({"preferred": next(choices), "reason": "timing"})

    with pytest.raises(ValidationError, match="preferred"):
        screen("left", "right", ask)
