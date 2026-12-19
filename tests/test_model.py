"""模型模块测试：配置读取、提示词和非流式请求。"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from openai import OpenAI

from mircoskydive.model import ask_model, create_client, load_model, system_prompt


def write_configs(folder: Path) -> tuple[Path, Path]:
    auth = folder / "auth.json"
    models = folder / "models.json"
    auth.write_text(json.dumps({"opencode-go": {"key": "sk-test"}}), encoding="utf-8")
    models.write_text(
        json.dumps(
            {
                "opencode-go": {
                    "models": [
                        {"id": "deepseek-v4.1-flash", "baseUrl": "https://example.com/v1/"},
                    ]
                }
            }
        ),
        encoding="utf-8",
    )
    return auth, models


def test_load_model_reads_key_and_base_url(tmp_path: Path) -> None:
    auth, models = write_configs(tmp_path)
    assert load_model(auth, models) == ("sk-test", "https://example.com/v1")


def test_load_model_missing_model(tmp_path: Path) -> None:
    auth, models = write_configs(tmp_path)
    models.write_text(json.dumps({"opencode-go": {"models": []}}), encoding="utf-8")
    with pytest.raises(RuntimeError, match="找不到模型"):
        load_model(auth, models)


def test_create_client_forwards_config(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    class FakeOpenAI:
        def __init__(self, **kwargs: Any) -> None:
            captured.update(kwargs)

    monkeypatch.setattr("mircoskydive.model.OpenAI", FakeOpenAI)
    create_client("sk-key", "https://example.com/v1")
    assert captured["api_key"] == "sk-key"
    assert captured["base_url"] == "https://example.com/v1"
    assert captured["default_headers"]["x-opencode-client"] == "microskydive"
    assert captured["default_headers"]["x-opencode-session"]


def test_system_prompt_contains_size_and_rules() -> None:
    prompt = system_prompt(1280, 800)
    assert "1280x800" in prompt
    assert "win+r" in prompt
    assert "下载" in prompt
    assert "ok" in prompt


def test_ask_model_is_non_streaming() -> None:
    captured: dict[str, Any] = {}
    response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="click 640 400\nok"))])

    class FakeCompletions:
        def create(self, **kwargs: Any) -> Any:
            captured.update(kwargs)
            return response

    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))
    reply = ask_model(cast(OpenAI, fake_client), "系统", "任务", "data:image/jpeg;base64,abc")
    assert reply == "click 640 400\nok"
    assert captured["model"] == "deepseek-v4.1-flash"
    assert captured.get("stream") is not True
    assert captured["messages"][0] == {"role": "system", "content": "系统"}
    assert captured["messages"][1]["content"][1]["image_url"]["url"] == "data:image/jpeg;base64,abc"
