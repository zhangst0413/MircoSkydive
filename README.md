# MircoSkydive

一个极简、面向初学者的桌面操控代理：视觉模型观察屏幕截图，用简单的文本命令
（`click`、`type`、`press`、`wait`、`ok`、`fail`）回答，本程序负责执行这些命令
并再次观察，直到模型写出 `ok`。

> **重要说明：本实现不是实时视频流版本的 Skydive。**
>
> OpenAI Skydive 的核心是持续把实时屏幕视频流送给模型，从而获得极快的响应速度。
> 本项目每一步只截取**一张静态截图**，发送一次**非流式**模型请求，等完整回复后
> 再执行命令并重新截图。它只是受 Skydive 启发的极简截图式桌面代理，不能当作
> “最小化实时 Skydive 实现”，速度也无法达到实时视频流的水平。

## 为什么没有实现实时视频流

已检查 `opencode-go` 的实时模型列表：

```text
https://opencode.ai/inference/go/openai/v1/models
```

结果：

- Go 模型类型只有 `chat`、`decision`、`embedding`，**没有 `realtime` 视频流模型**
- 有 17 个 Go 模型支持把完整 `video/mp4` 等**视频文件**作为单次请求输入，但这不是
  连续视频帧流：仍然是一次 HTTP 请求、上传完整文件、等待完整推理后返回文本
- 当前使用的 `deepseek-v4.1-flash` 只支持文本和图片，不支持视频

因此，使用 `opencode-go` 无法实现真正的实时屏幕视频流。若要达到 Skydive 式的实时
速度，需要更换为支持连续视频帧输入的 Realtime/Live API（如 WebSocket/WebRTC 视频
流接口）或本地实时视觉模型。

## 工作方式

```text
截图 → 非流式模型请求 → 解析完整回复中的命令 → 依次执行 → 重新截图
```

每次先截取一张桌面截图，通过 `openai` SDK 发送给模型并等待完整文本回复，然后依次
执行回复中的命令（`click`、`type`、`press`、`wait`），直到模型写出 `ok` 或达到
`--max-steps` 上限。模型使用 `deepseek-v4.1-flash`，非流式请求。

因此每一步至少需要一次完整的模型请求，通常耗时数秒；这是当前架构的固有限制，不是
单纯优化循环就能解决的。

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
