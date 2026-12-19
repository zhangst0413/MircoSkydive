"""与视觉模型通信：读取配置、构造提示词、请求模型。"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

AUTH_PATH = Path.home() / ".pi" / "agent" / "auth.json"
MODELS_PATH = Path.home() / ".pi" / "agent" / "models-store.json"
PROVIDER = "opencode-go"
MODEL = "deepseek-v4.1-flash"
SESSION = uuid.uuid4().hex


def load_model(auth_path: Path = AUTH_PATH, models_path: Path = MODELS_PATH) -> tuple[str, str]:
    """从 opencode-go 配置文件读取 API Key 和接口基础地址。"""
    auth = json.loads(auth_path.read_text(encoding="utf-8"))
    key = str(auth[PROVIDER]["key"])
    store = json.loads(models_path.read_text(encoding="utf-8"))
    model = next((item for item in store[PROVIDER]["models"] if item.get("id") == MODEL), None)
    if model is None:
        raise RuntimeError(f"在 {models_path} 中找不到模型 {MODEL!r}")
    return key, str(model["baseUrl"]).rstrip("/")


def create_client(key: str, base_url: str) -> OpenAI:
    """创建带 opencode-go 请求头的 OpenAI 兼容客户端。"""
    return OpenAI(
        api_key=key,
        base_url=base_url,
        default_headers={
            "User-Agent": "microskydive/0.1.0",
            "x-opencode-client": "microskydive",
            "x-opencode-session": SESSION,
        },
    )


def ask_model(client: OpenAI, system: str, text: str, image_uri: str) -> str:
    """把系统提示词、任务和截图发给模型，返回完整文本回复。"""
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": system},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": text},
                {"type": "image_url", "image_url": {"url": image_uri}},
            ],
        },
    ]
    response = client.chat.completions.create(model=MODEL, messages=messages, max_tokens=1024)
    return response.choices[0].message.content or ""


def system_prompt(image_w: int, image_h: int) -> str:
    """构造告诉模型屏幕尺寸、可用命令和安全规则的系统提示词。"""
    return f"""你控制一台 Windows 电脑的桌面。附带截图尺寸为 {image_w}x{image_h} 像素；
坐标均以这张图片的像素为单位，原点在左上角。

只写命令，每行一条，不要使用 Markdown，也不要解释：
  click X Y          左键点击
  type "text"        在当前焦点窗口输入文字
  press KEY+KEY      按键，例如 press enter、press ctrl+c、press win+r
  wait MS            等待若干毫秒
  ok                 任务已完成
  fail "why"         无法完成该任务

注意：
- 只做用户要求的事，只操作目标应用窗口。
- 不要点击屏幕右下角的系统托盘（Wi-Fi、音量、电源、时间）。
- 需要打开应用时，用 press win+r，再输入应用名并按 enter。
- 刚打开应用时先结束本轮，让程序重新截图确认。
- 点击下载链接后先等待并重新截图确认下载结果，再写 ok。
- 只有确认任务真正完成后，才单独一行写 ok。"""
