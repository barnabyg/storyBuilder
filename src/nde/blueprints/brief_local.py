"""Loopback-only, replayable calls for brief construction and evaluation."""

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import httpx
from pydantic import BaseModel

from nde.files import write_text_lf
from nde.llm.kobold import final_answer

MODEL = "koboldcpp/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002"
DENSE_MODEL = "koboldcpp/Qwen3.8-27B-Q4_K_M"
URL = "http://127.0.0.1:5001/v1/chat/completions"
DEVELOPMENT = 3


class StudyInterruptedError(RuntimeError):
    """Leave unattempted work available after a service or replay problem."""


def save(path: Path, data: object) -> None:
    pending = path.with_suffix(".pending")
    write_text_lf(pending, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    pending.replace(path)


def _claim(path: Path, log: dict[str, object]) -> None:
    """Publish a complete request exclusively before sending it."""
    with TemporaryDirectory(dir=path.parent) as directory:
        staged = Path(directory) / "request.staging"
        write_text_lf(staged, json.dumps(log))
        if os.name == "nt":
            staged.rename(path)  # Windows rename refuses to replace an existing destination.
        else:
            path.hardlink_to(staged)


def _recover(path: Path, body: dict[str, object]) -> dict[str, Any]:
    saved = json.loads(path.read_bytes())
    if saved["request"] != body or saved["url"] != URL:
        raise StudyInterruptedError(f"Saved request differs at {path}")
    pending = path.with_suffix(".pending")
    if saved["status"] == "started" and pending.exists():
        try:
            completed = json.loads(pending.read_bytes())
        except (UnicodeError, json.JSONDecodeError):
            return saved
        if completed.get("request") != body or completed.get("url") != URL:
            raise StudyInterruptedError(f"Pending request differs at {pending}")
        if completed.get("status") in ("valid", "failed"):
            pending.replace(path)
            return completed
    return saved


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
    resume: bool = False
    generation_schema: dict[str, Any] | None = None

    def _request(self, prompt: str, schema: type[BaseModel]) -> dict[str, object]:
        seed, judge = self.seed, self.judge
        instruction = (
            prompt
            + "\nReturn only JSON matching this schema:\n"
            + json.dumps(self.generation_schema or schema.model_json_schema())
        )
        model = os.environ.get("NDE_BRIEF_MODEL", MODEL)
        if model not in (MODEL, DENSE_MODEL):
            raise ValueError("Unsupported NDE_BRIEF_MODEL")
        body: dict[str, object] = {
            "model": model,
            "seed": seed,
            "temperature": 0 if judge else 0.8,
            "max_tokens": 24000 if judge else 6000,
            "messages": [{"role": "user", "content": instruction}],
            "chat_template_kwargs": {"enable_thinking": False},
        }
        if self.generation_schema is not None:
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": schema.__name__, "schema": self.generation_schema},
            }
        if judge:
            body.update(
                reasoning_effort="xhigh",
                chat_template_kwargs={"enable_thinking": True, "reasoning_effort": "xhigh"},
            )
        return body

    def ask[T: BaseModel](self, step: str, prompt: str, schema: type[T]) -> T:
        """One attempt per step. Keep invalid answers and never retry selectively."""
        path = self.folder / f"{step}.json"
        body = self._request(prompt, schema)
        log: dict[str, object] = {
            "version": 1,
            "url": URL,
            "request": body,
            "retries": 0,
            "cost_usd": 0,
            "status": "started",
            "usage": None,
        }
        if path.exists():
            if not self.resume:
                raise FileExistsError(path)
            saved = _recover(path, body)
            if saved["status"] != "valid":
                raise ValueError(f"Retained {saved['status']} attempt at {path}")
            return self._parse(saved["answer"], schema, saved)
        _claim(path, log)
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
            answer = final_answer(message, finish) if self.judge else message["content"]
            log["answer"] = answer
            if self.resume and data["model"] != body["model"]:
                raise StudyInterruptedError(f"Unexpected local model at {path}")
            if data["model"] != body["model"] or finish != "stop":
                raise ValueError("Unexpected local model or incomplete answer")
            if self.judge and not answer:
                raise ValueError("Missing or invalid KoboldCpp thinking response")
            if not data.get("usage"):
                raise ValueError("Missing KoboldCpp token usage")
            result = self._parse(answer, schema, log)
            log.update(status="valid")
            return result
        except Exception as error:
            log.update(status="failed", error=str(error))
            if self.resume and (
                isinstance(error, httpx.TransportError)
                or (isinstance(error, httpx.HTTPStatusError) and error.response.is_server_error)
            ):
                raise StudyInterruptedError(str(error)) from error
            raise
        finally:
            log.update(elapsed_s=time.monotonic() - start)
            save(path, log)

    def _parse[T: BaseModel](self, answer: str, schema: type[T], log: dict[str, object]) -> T:
        raw = answer.strip().removeprefix("```json").removesuffix("```").strip()
        return schema.model_validate_json(_ending_case(raw, log) if self.normalize_ending else raw)
