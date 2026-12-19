# MircoSkydive

一个极简、面向初学者的 Skydive 实现。视觉模型观察屏幕截图，用简单的文本命令
（`click`、`type`、`press`、`wait`、`ok`、`fail`）回答，本程序负责执行这些命令
并再次观察，直到模型写出 `ok`。

## 工作方式

每次先截取一张桌面截图，发送给模型并等待完整回复，然后依次执行回复中的命令，
再重新截图进入下一轮。模型使用 `deepseek-v4.1-flash`，非流式请求。

## 项目结构

代码按功能拆分在 `src/mircoskydive/` 中：

- `__init__.py`：命令行入口
- `model.py`：读取模型配置、创建 OpenAI 客户端、构造提示词和请求模型
- `commands.py`：解析和格式化文本命令
- `screen.py`：截屏并压缩为 JPEG
- `desktop.py`：DPI 感知和 Windows 鼠标键盘输入
- `agent.py`：观察 → 询问模型 → 执行命令的主循环

## 运行

```bash
uv sync

# 试运行（默认）：模型能看到屏幕并打印它打算做什么，
# 但不会真正点击或输入任何内容。
uv run mircoskydive "点击屏幕正中央"

# 实时模式：在 Windows 上真正移动鼠标和输入文字。
uv run mircoskydive --live "打开记事本并输入 hello"
```

选项：`--live`、`--max-steps N`。

API Key 和接口地址从 `~/.pi/agent/auth.json` 与
`~/.pi/agent/models-store.json` 读取（提供方 `opencode-go`，模型
`deepseek-v4.1-flash`）。

## 开发与测试

```bash
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
```
