"""Loopback-only, replayable calls for brief construction and evaluation."""

import json
import time
from dataclasses import dataclass
from pathlib import Path

import httpx
from pydantic import BaseModel

from nde.files import write_text_lf
from nde.llm.kobold import final_answer

MODEL = "koboldcpp/Qwen3.8-27B-Q4_K_M"
URL = "http://127.0.0.1:5001/v1/chat/completions"


def save(path: Path, data: object) -> None:
    write_text_lf(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def _ending_case(raw: str, log: dict[str, object]) -> str:
    """Normalise only the generated enum spelling. Keep the original answer in the log."""
    data = json.loads(raw)
    try:
        ending = data.get("final", data)["brief"]["ending_constraint"]
        kind = ending["kind"]
    except (AttributeError, KeyError, TypeError):
        return raw
    if isinstance(kind, str) and kind != kind.lower():
        log["ending_case_from"] = kind
        ending["kind"] = kind.lower()
        return json.dumps(data)
    return raw


@dataclass(frozen=True)
class Local:
    folder: Path
    seed: int
    judge: bool = False
    normalize_ending: bool = False

    def ask[T: BaseModel](self, step: str, prompt: str, schema: type[T]) -> T:
        """One attempt per step. Keep invalid answers and never retry selectively."""
        seed, judge = self.seed, self.judge
        path = self.folder / f"{step}.json"
        if path.exists():
            raise FileExistsError(path)
        instruction = (
            prompt
            + "\nReturn only JSON matching this schema:\n"
            + json.dumps(schema.model_json_schema())
        )
        body: dict[str, object] = {
            "model": MODEL,
            "seed": seed,
            "temperature": 0 if judge else 0.8,
            "max_tokens": 24000 if judge else 6000,
            "messages": [{"role": "user", "content": instruction}],
            "chat_template_kwargs": {"enable_thinking": False},
        }
        if judge:
            body.update(
                reasoning_effort="xhigh",
                chat_template_kwargs={"enable_thinking": True, "reasoning_effort": "xhigh"},
            )
        log: dict[str, object] = {
            "version": 1,
            "url": URL,
            "request": body,
            "retries": 0,
            "cost_usd": 0,
            "status": "started",
            "usage": None,
        }
        save(path, log)
        start = time.monotonic()
        try:
            response = httpx.post(
                URL, json=body, timeout=7200, trust_env=False, follow_redirects=False
            )
            log["http_status"] = response.status_code
            response.raise_for_status()
            data = response.json()
            # Even an unusable choice can have billable token counts.
            log.update(model=data.get("model"), usage=data.get("usage"))
            choice = data["choices"][0]
            finish = choice["finish_reason"]
            log["finish"] = finish
            message = choice["message"]
            answer = final_answer(message, finish) if judge else message["content"]
            log["answer"] = answer
            if data["model"] != MODEL or finish != "stop":
                raise ValueError("Unexpected local model or incomplete answer")
            if judge and not answer:
                raise ValueError("Missing or invalid KoboldCpp thinking response")
            if not data.get("usage"):
                raise ValueError("Missing KoboldCpp token usage")
            raw = answer.strip().removeprefix("```json").removesuffix("```").strip()
            result = schema.model_validate_json(
                _ending_case(raw, log) if self.normalize_ending else raw
            )
            log.update(status="valid")
            return result
        except Exception as error:
            log.update(status="failed", error=str(error))
            raise
        finally:
            log.update(elapsed_s=time.monotonic() - start)
            save(path, log)
