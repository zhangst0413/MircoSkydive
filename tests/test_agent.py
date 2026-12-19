"""主循环测试：模拟模型回复，验证试运行、多轮、错误处理和失败场景。"""

from __future__ import annotations

from typing import Any, cast

import pytest
from openai import OpenAI

from mircoskydive import agent
from mircoskydive.commands import Command

GEOM = ("data:image/jpeg;base64,xxx", 1280, 800, 2880, 1800)
CLIENT = cast(OpenAI, None)


def test_dry_run_executes_and_stops(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[tuple[Command, bool, int, int, int, int]] = []
    monkeypatch.setattr(agent, "capture_screen", lambda: GEOM)
    monkeypatch.setattr(agent, "ask_model", lambda *args: "click 640 400\nwait 1\nok")

    def fake_execute(cmd: Command, live: bool, iw: int, ih: int, sw: int, sh: int) -> str:
        calls.append((cmd, live, iw, ih, sw, sh))
        return "试运行"

    monkeypatch.setattr(agent, "execute", fake_execute)
    assert agent.run_task("任务", client=CLIENT, live=False, max_steps=3) is True
    assert [call[0] for call in calls] == [("click", [640, 400]), ("wait", [1])]
    assert all(call[1] is False for call in calls)
    assert "完成" in capsys.readouterr().out


def test_live_loops_until_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    replies = iter(["press win+r", 'press ctrl+n\ntype "hello"', "ok"])
    monkeypatch.setattr(agent, "capture_screen", lambda: GEOM)
    monkeypatch.setattr(agent, "ask_model", lambda *args: next(replies))
    executed: list[Command] = []
    monkeypatch.setattr(agent, "execute", lambda cmd, *args: executed.append(cmd) or "ok")

    assert agent.run_task("任务", client=CLIENT, live=True, max_steps=4) is True
    assert executed == [
        ("press", [["win", "r"]]),
        ("press", [["ctrl", "n"]]),
        ("type", ["hello"]),
    ]


def test_live_continues_after_execute_error(monkeypatch: pytest.MonkeyPatch) -> None:
    replies = iter(["press win+e\nok", "ok"])
    seen_text: list[str] = []

    def fake_ask(client: OpenAI, system: str, text: str, image_uri: str) -> str:
        seen_text.append(text)
        return next(replies)

    def fake_execute(cmd: Command, *args: Any) -> str:
        raise RuntimeError("未知按键：win")

    monkeypatch.setattr(agent, "capture_screen", lambda: GEOM)
    monkeypatch.setattr(agent, "ask_model", fake_ask)
    monkeypatch.setattr(agent, "execute", fake_execute)
    assert agent.run_task("任务", client=CLIENT, live=True, max_steps=3) is True
    assert len(seen_text) == 2
    assert "错误：未知按键：win" in seen_text[1]


def test_fail_prose_and_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(agent, "capture_screen", lambda: GEOM)
    monkeypatch.setattr(agent, "ask_model", lambda *args: 'fail "做不到"')
    assert agent.run_task("任务", client=CLIENT, live=True, max_steps=2) is False

    monkeypatch.setattr(agent, "ask_model", lambda *args: "只是一段普通文字")
    assert agent.run_task("任务", client=CLIENT, live=True, max_steps=2) is False

    monkeypatch.setattr(agent, "ask_model", lambda *args: "wait 0")
    monkeypatch.setattr(agent, "execute", lambda cmd, *args: "已等待 0ms")
    assert agent.run_task("任务", client=CLIENT, live=True, max_steps=2) is False
