"""主循环：观察屏幕 -> 询问模型 -> 执行命令，直到模型说 ok。"""

from __future__ import annotations

from openai import OpenAI

from .commands import fmt, parse_line
from .desktop import execute
from .model import ask_model, system_prompt
from .screen import capture_screen


def run_task(task: str, *, client: OpenAI, live: bool, max_steps: int) -> bool:
    """执行一个任务；成功返回 True，否则返回 False。"""
    history: list[str] = []
    for step in range(1, max_steps + 1):
        image_uri, image_w, image_h, screen_w, screen_h = capture_screen()
        print(f"[观察 {step}] 屏幕 {screen_w}x{screen_h}，图片 {image_w}x{image_h}")
        text = f"任务：{task}\n"
        if history:
            text += "已执行：\n" + "".join(f"- {item}\n" for item in history[-12:])
        reply = ask_model(client, system_prompt(image_w, image_h), text, image_uri)
        commands = [cmd for line in reply.splitlines() if (cmd := parse_line(line)) is not None]
        if not commands:
            print("模型没有给出可用命令。原始回复：")
            print(reply[:1000])
            return False

        verdict = ""
        for cmd in commands:
            print(f"  {fmt(cmd)}")
            if cmd[0] == "ok":
                verdict = "ok"
                break
            if cmd[0] == "fail":
                verdict = "fail"
                break
            try:
                result = execute(cmd, live, image_w, image_h, screen_w, screen_h)
            except RuntimeError as error:
                result = f"错误：{error}"
                print(f"    -> {result}")
                history.append(f"{fmt(cmd)} -> {result}")
                break
            print(f"    -> {result}")
            history.append(f"{fmt(cmd)} -> {result}")
        if verdict == "ok":
            print("完成。")
            return True
        if verdict == "fail":
            print("模型表示无法完成该任务。")
            return False
        if not live:
            print("试运行：没有发送任何输入。使用 --live 可真正操控桌面。")
            return False
    print(f"已达到 {max_steps} 次观察上限，已停止。")
    return False
