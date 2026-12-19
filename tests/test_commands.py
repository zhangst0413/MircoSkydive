import pytest

from mircoskydive.commands import fmt, parse_line, unquote


def test_parse_click_variants() -> None:
    assert parse_line("click 640 400") == ("click", [640, 400])
    assert parse_line("- click(10, 20)") == ("click", [10, 20])
    assert parse_line("1. click 30 40") == ("click", [30, 40])
    assert parse_line("`click 5 6`") == ("click", [5, 6])
    assert parse_line("click 10") is None
    assert parse_line("click the blue button") is None


def test_parse_type_fail_ok() -> None:
    assert parse_line('type "hello"') == ("type", ["hello"])
    assert parse_line('type "你好\\"世界"') == ("type", ['你好"世界'])
    assert parse_line("type unquoted") is None
    assert parse_line('fail "no button"') == ("fail", ["no button"])
    assert parse_line("fail blocked") == ("fail", ["blocked"])
    assert parse_line("fail") == ("fail", ["failed"])
    assert parse_line("ok") == ("ok", [])


def test_parse_press_and_wait() -> None:
    assert parse_line("press ctrl+c") == ("press", [["ctrl", "c"]])
    assert parse_line("press Enter") == ("press", [["enter"]])
    assert parse_line("press win+r") == ("press", [["win", "r"]])
    assert parse_line("wait 500") == ("wait", [500])
    assert parse_line("wait 1.5") == ("wait", [1])
    assert parse_line("wait") is None


@pytest.mark.parametrize(
    "line",
    ["", "Here is the plan:", "```", "```text", "click the blue button", "drag 1 2 3 4"],
)
def test_parse_ignores_prose_and_unsupported_commands(line: str) -> None:
    assert parse_line(line) is None


def test_unquote_and_fmt() -> None:
    assert unquote('"hello"') == "hello"
    assert unquote('"broken') == '"broken'
    assert fmt(("click", [10, 20])) == "click 10 20"
    assert fmt(("type", ["你好"])) == 'type "你好"'
    assert fmt(("press", [["ctrl", "c"]])) == "press ctrl+c"
    assert fmt(("ok", [])) == "ok"
    assert fmt(("fail", ["做不到"])) == 'fail "做不到"'
