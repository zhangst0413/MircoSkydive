import pytest

from mircoskydive.desktop import execute, key_codes, to_screen

GEOM = (1280, 800, 2880, 1800)


def test_key_codes() -> None:
    assert key_codes(["ctrl", "c"]) == [0x11, 0x43]
    assert key_codes(["win", "r"]) == [0x5B, 0x52]
    assert key_codes(["enter"]) == [0x0D]
    assert key_codes(["a"]) == [ord("A")]
    with pytest.raises(RuntimeError, match="未知按键"):
        key_codes(["notakey"])


def test_to_screen_maps_and_clamps() -> None:
    assert to_screen(640, 400, *GEOM) == (1440, 900)
    assert to_screen(-50, -50, *GEOM) == (0, 0)
    assert to_screen(9999, 9999, *GEOM) == (2879, 1799)


def test_dry_run_click_maps() -> None:
    assert execute(("click", [640, 400]), False, *GEOM) == "试运行：将点击 (1440, 900)"


def test_dry_run_type_press_do_not_send_input() -> None:
    assert execute(("type", ["hello"]), False, *GEOM) == "试运行：将输入 'hello'"
    assert execute(("press", [["ctrl", "c"]]), False, *GEOM) == "试运行：将按键 ctrl+c"


def test_wait_is_clamped(monkeypatch: pytest.MonkeyPatch) -> None:
    slept: list[float] = []
    monkeypatch.setattr("mircoskydive.desktop.time.sleep", lambda seconds: slept.append(seconds))
    assert execute(("wait", [50000]), False, *GEOM) == "已等待 10000ms"
    assert slept == [10.0]
