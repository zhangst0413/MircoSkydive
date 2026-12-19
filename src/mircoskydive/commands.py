"""解析模型输出的文本命令，并把命令格式化回可读文本。"""

from __future__ import annotations

import json
import re
from typing import Any

Command = tuple[str, list[Any]]


def unquote(text: str) -> str:
    """将 '"hello"' 解析为 'hello'；JSON 格式损坏时退回到去掉首尾引号。"""
    end = text.rfind('"')
    if end <= 0:
        return text
    try:
        value = json.loads(text[: end + 1])
    except json.JSONDecodeError:
        return text[1:end]
    return value if isinstance(value, str) else str(value)


def parse_line(line: str) -> Command | None:
    """把模型输出的一行解析为 ('动词', [参数])；普通文字返回 None。"""
    text = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line).strip().strip("`").strip()
    match = re.match(r"([A-Za-z_]+)\b\s*[(:]?\s*(.*)$", text)
    if not match:
        return None
    verb = match.group(1).lower()
    rest = match.group(2).strip()

    if verb == "ok":
        return ("ok", [])
    if verb == "fail":
        return ("fail", [unquote(rest) if rest.startswith('"') else rest or "failed"])
    if verb == "type":
        return ("type", [unquote(rest)]) if rest.startswith('"') else None
    if verb == "press":
        keys = [k for k in re.split(r"\s*\+\s*|\s+", rest.strip("\"' ").lower()) if k]
        return ("press", [keys]) if keys else None
    if verb == "wait":
        numbers = re.findall(r"-?\d+(?:\.\d+)?", rest)
        return ("wait", [int(float(numbers[0]))]) if numbers else None
    if verb == "click":
        numbers = re.findall(r"-?\d+", rest)
        return ("click", [int(numbers[0]), int(numbers[1])]) if len(numbers) >= 2 else None
    return None


def fmt(cmd: Command) -> str:
    """把解析后的命令格式化回规范文本。"""
    verb, args = cmd
    if verb == "type":
        return f"type {json.dumps(args[0], ensure_ascii=False)}"
    if verb == "press":
        return f"press {'+'.join(args[0])}"
    if verb == "fail":
        return f"fail {json.dumps(args[0], ensure_ascii=False)}"
    return verb if not args else f"{verb} " + " ".join(str(arg) for arg in args)
