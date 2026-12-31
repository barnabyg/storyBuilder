import json
from pathlib import Path

import httpx
import pytest

from nde.blueprints.discovery_screen import PROFILE, screen
from nde.patterns import define
from tests.conftest import REPO
from tests.test_discovery_report import example


def test_blind_review_and_offline_replay(tmp_path: Path) -> None:
    cfg = define.load(REPO / "configs" / PROFILE).config
    entry = example()
    seeds: list[int] = []

    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seeds.append(body["seed"])
        context = json.loads(body["messages"][1]["content"].splitlines()[-1])
        if "scene_starts" in context:
            assert set(context) == {"scene_starts"}
            payoff = entry.definition.payoffs[0].model_dump() | {"explanation": "supports escape"}
            answer = json.dumps({"payoffs": [payoff]})
        else:
            assert len(context) == len(entry.definition.payoffs) + 1
            assert all("origin" not in claim for claim in context)
            reviews = [
                {"id": i, "verdict": "keep", "reason": "source"} for i in range(len(context))
            ]
            answer = json.dumps({"reviews": [] if len(seeds) == 2 else reviews})
        message = {"content": answer, "reasoning_content": "fixture"}
        choice = {"message": message, "finish_reason": "stop"}
        return httpx.Response(200, json={"choices": [choice], "usage": {}})

    with httpx.Client(base_url="http://test/", transport=httpx.MockTransport(respond)) as client:
        result = screen(entry, tmp_path, cfg, client)
        assert screen(entry, tmp_path, cfg, client) == result
    assert seeds == [2600, 2600, 2601]
    assert ("separate", 0) in result.origin
    assert ("combined", 0) in result.origin
    assert screen(entry, tmp_path, cfg, None) == result
    path = tmp_path / f"{entry.source.id}-verify.json"
    path.write_text(result.model_copy(update={"origin": []}).model_dump_json(), encoding="utf-8")
    with pytest.raises(ValueError, match="origins"):
        screen(entry, tmp_path, cfg, None)
