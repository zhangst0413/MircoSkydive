"""MicroSkydive：用视觉模型控制 Windows 桌面的最小实现。

模块划分：
  model.py     读取模型配置、OpenAI 客户端、流式请求和提示词
  commands.py  解析流式文本和模型命令
  screen.py    截屏并压缩图片
  desktop.py   安全限制和 Windows 鼠标键盘输入
  agent.py     观察-思考-执行主循环（流式逐行执行）
  __init__.py  命令行入口
"""

from __future__ import annotations

import argparse
import sys

from openai import OpenAIError

from .agent import run_task
from .model import create_client, load_model


def main(argv: list[str] | None = None) -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        prog="mircoskydive",
        description="MicroSkydive：视觉模型观察你的屏幕并控制它。",
    )
    parser.add_argument("task", nargs="*", help="要做什么，用自然语言描述")
    parser.add_argument("--live", action="store_true", help="真正点击和输入（默认仅试运行）")
    parser.add_argument("--max-steps", type=int, default=10, help="停止前最多观察屏幕的次数")
    args = parser.parse_args(argv)
    task = " ".join(str(part) for part in args.task).strip()
    if not task:
        parser.error('请提供任务描述，例如：uv run mircoskydive "点击屏幕正中央"')
    try:
        key, base_url = load_model()
        client = create_client(key, base_url)
        run_task(task, client=client, live=bool(args.live), max_steps=int(args.max_steps))
    except (OSError, KeyError, ValueError, RuntimeError, OpenAIError) as error:
        raise SystemExit(f"错误：{error}") from error


if __name__ == "__main__":
    main()
