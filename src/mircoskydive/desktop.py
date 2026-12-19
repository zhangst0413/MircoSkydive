"""Windows 桌面输入：点击、输入文字、按键、等待。"""

from __future__ import annotations

import ctypes
import time
from typing import Any

from .commands import Command

ACTION_DELAY = 0.35  # 实时操作后的短暂等待，让窗口跟上
KEYUP, KEY_UNICODE = 0x0002, 0x0004
LEFTDOWN, LEFTUP = 0x0002, 0x0004

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # 高 DPI 下使用物理像素坐标
except (AttributeError, OSError):
    pass

VK = {
    "enter": 0x0D,
    "esc": 0x1B,
    "tab": 0x09,
    "space": 0x20,
    "backspace": 0x08,
    "delete": 0x2E,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pagedown": 0x22,
    "ctrl": 0x11,
    "shift": 0x10,
    "alt": 0x12,
    "win": 0x5B,
}


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class INPUT(ctypes.Structure):
    # type=1 表示键盘输入；_pad 用于对齐 Windows INPUT 结构体大小
    _fields_ = [("type", ctypes.c_ulong), ("ki", KEYBDINPUT), ("_pad", ctypes.c_byte * 8)]


def user32() -> Any:
    return ctypes.windll.user32  # type: ignore[attr-defined]


def key_codes(keys: list[str]) -> list[int]:
    """把按键名转换为虚拟键码。"""
    codes: list[int] = []
    for key in keys:
        vk = VK.get(key)
        if vk is None and len(key) == 1 and key.isalnum():
            vk = ord(key.upper())
        if vk is None:
            raise RuntimeError(f"未知按键：{key}")
        codes.append(vk)
    return codes


def send_events(events: list[tuple[int, int, int]]) -> None:
    """发送键盘事件列表：(虚拟键码, 扫描码, 标志)。"""
    if not events:
        return
    array = (INPUT * len(events))()
    for index, (vk, scan, flags) in enumerate(events):
        array[index].type = 1  # INPUT_KEYBOARD
        array[index].ki = KEYBDINPUT(vk, scan, flags, 0, 0)
    if user32().SendInput(len(events), array, ctypes.sizeof(INPUT)) != len(events):
        raise RuntimeError("SendInput 被 Windows 拦截")


def press_keys(keys: list[str]) -> None:
    codes = key_codes(keys)
    scans = [int(user32().MapVirtualKeyW(vk, 0)) for vk in codes]
    events = [(vk, scan, 0) for vk, scan in zip(codes, scans, strict=True)]
    events += [(vk, scan, KEYUP) for vk, scan in zip(reversed(codes), reversed(scans), strict=True)]
    send_events(events)


def type_text(text: str) -> None:
    events: list[tuple[int, int, int]] = []
    for char in text:
        if char == "\n":
            send_events(events)
            events.clear()
            press_keys(["enter"])
            continue
        units = char.encode("utf-16-le")
        for index in range(0, len(units), 2):
            unit = int.from_bytes(units[index : index + 2], "little")
            events.append((0, unit, KEY_UNICODE))
            events.append((0, unit, KEY_UNICODE | KEYUP))
    send_events(events)


def to_screen(x: int, y: int, image_w: int, image_h: int, screen_w: int, screen_h: int) -> tuple[int, int]:
    """把截图坐标换算为屏幕物理坐标，并限制在屏幕范围内。"""
    sx = max(0, min(screen_w - 1, round(x * screen_w / image_w)))
    sy = max(0, min(screen_h - 1, round(y * screen_h / image_h)))
    return sx, sy


def execute(cmd: Command, live: bool, image_w: int, image_h: int, screen_w: int, screen_h: int) -> str:
    """执行一条命令；试运行（live=False）时只返回说明。"""
    verb, args = cmd
    if verb == "wait":
        ms = max(0, min(int(args[0]), 10_000))
        time.sleep(ms / 1000)
        return f"已等待 {ms}ms"
    if verb == "type":
        if not live:
            return f"试运行：将输入 {args[0]!r}"
        type_text(str(args[0]))
    elif verb == "press":
        if not live:
            return f"试运行：将按键 {'+'.join(args[0])}"
        press_keys([str(key) for key in args[0]])
    else:  # click
        sx, sy = to_screen(int(args[0]), int(args[1]), image_w, image_h, screen_w, screen_h)
        if not live:
            return f"试运行：将点击 ({sx}, {sy})"
        user32().SetCursorPos(sx, sy)
        user32().mouse_event(LEFTDOWN, 0, 0, 0, 0)
        user32().mouse_event(LEFTUP, 0, 0, 0, 0)
    time.sleep(ACTION_DELAY)
    return "ok"
