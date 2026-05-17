# LlamaGUI — llama.cpp 图形化管理工具

[English](#english) | 中文

一个基于 Tkinter 的桌面 GUI 应用，用于管理和使用 [llama.cpp](https://github.com/ggerganov/llama.cpp) 的本地大语言模型。通过图形化界面启动 llama-server、配置所有运行参数、进行 OpenAI 兼容的流式对话，支持视觉识别、思考推理（Chain-of-Thought）和工具调用（Function Calling）。

## 功能特性

- **一键启动/停止 llama-server**：自动管理子进程生命周期、健康检查、日志捕获，退出时强制清理（atexit 安全网）
- **Model Router 模式**：设置模型目录后以 Router 模式启动，运行时动态加载/卸载模型，无需重启服务器
- **模型加载/卸载管理**：顶部工具栏下拉选择已加载模型，参数面板一键加载/卸载 GGUF 文件
- **OpenAI 兼容聊天 API**：通过 `/v1/chat/completions` 端点进行 SSE 流式对话
- **完整参数配置**：10 个分类面板，覆盖 llama-server 所有 CLI 参数，悬浮提示说明每个参数的作用
- **视觉识别（Vision）**：支持上传图片（PNG/JPG/GIF/BMP/WebP），自动编码为 data URI，需配合 mmproj 投影器使用
- **思考推理（Thinking）**：支持 DeepSeek 等推理格式，实时流式显示模型的思考过程
- **工具调用（Tool Calling）**：可视化编辑器定义工具 JSON Schema，模型调用后输入执行结果继续对话
- **服务器日志查看器**：深色终端风格，实时显示 stdout/stderr，自动语法高亮
- **高级加速特性面板**：日志页内置 TurboQuant、DFlash、CopySpec 等高级特性的说明与用法参考
- **中英双语界面**：一键切换，所有 UI 文本、参数标签、工具提示同步更新
- **配置持久化**：自动保存到 `~/.llama_gui_config.json`，下次启动无需重新配置
- **命令行参数**：支持 CLI 参数快速覆盖配置

## 界面预览

```
┌──────────────────────────────────────────────────────────────┐
│ 服务器: 运行中 http://127.0.0.1:8080         [中 ⇄ EN]       │
│ [启动服务器] [停止服务器]  模型: [____.gguf ▼] [加载] [卸载]  │
├──────────────────────────────────────────────────────────────┤
│ [聊天]  [参数设置]  [服务器日志]                               │
│                                                               │
│ 系统提示词: [________________________________________________]│
│ [添加图片] [清除图片]                                          │
│ ┌─ 工具定义 ──────────────────────────────────────────────┐   │
│ │ [+ 添加工具] [全部清除]                                   │   │
│ │ 名称: [search] 描述: [搜索网页]  参数 JSON: {...}         │   │
│ └─────────────────────────────────────────────────────────┘   │
│                                                               │
│ 你: 请分析这张图片中的内容                                     │
│                                                               │
│ 助手:                                                         │
│ [思考中]                                                      │
│ 用户上传了一张照片...我需要仔细识别其中的物体和文字...           │
│                                                               │
│ 根据图片分析，可以看到...                                      │
│                                                               │
│ ┌─────────────────────────────────────────────────────────┐   │
│ │ [发送 (Ctrl+Enter)] [停止生成] [清空对话]                │   │
│ └─────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────┘
```

## 前置要求

| 组件 | 说明 |
|------|------|
| **Python** | 3.9+ |
| **llama.cpp** | 编译好的 `llama-server`（或 `llama-server.exe`），包含在 llama.cpp 项目中 |
| **GGUF 模型** | 一个 GGUF 格式的 LLM 模型文件 |
| **requests** | Python HTTP 库（`pip install requests`） |
| **mmproj 投影器** | （可选）多模态模型配套的视觉投影器文件，启用 Vision 功能时需要 |

### 获取 llama-server

```bash
# 克隆并编译 llama.cpp
git clone https://github.com/ggerganov/llama.cpp
cd llama.cpp
mkdir build && cd build
cmake .. -DGGML_CUDA=ON  # 如有 NVIDIA GPU
cmake --build . --config Release

# 编译产物位于 build/bin/Release/llama-server (Windows)
# 或 build/bin/llama-server (Linux/macOS)
```

#### ZAYA1 / Zyphra 模型用户注意

ZAYA1 使用 CCA 卷积注意力，目前仅支持单序列处理：
- 在 GUI 中设置**并行槽位 = 1**（否则加载模型时会崩溃）
- 如使用 MinGW/GCC 编译的 llama-server，在「额外 PATH」中填入 GCC 运行时 DLL 目录（如 WinLibs 的 `mingw64/bin`）

如需 TurboQuant / DFlash 等高级加速特性，可使用以下 fork：
- [BeeLlama.cpp](https://github.com/Anbeeld/beellama.cpp) — 最完整，含 Windows 预编译包
- [buun-llama-cpp](https://github.com/spiritbuun/buun-llama-cpp) — TCQ + DFlash 起源
- [luce-spec](https://github.com/luce-spec/llama-cpp-dflash) — 专注 DFlash 服务模式

## 安装

```bash
# 进入项目目录
cd llama_gui

# 安装 Python 依赖
pip install -r requirements.txt
# 或 pip install requests

# 运行
python llama_gui.py
```

也可以作为模块运行：

```bash
python -m llama_gui
```

## 快速开始

```bash
# 通过 CLI 参数快速启动（可选）
python llama_gui.py \
  --server-path ./llama-server \
  --model-path ./qwen2.5-7b-instruct-q4_k_m.gguf \
  --port 8080

# 或直接运行，在 GUI 中选择路径
python llama_gui.py
```

1. 打开应用后，切换到「参数设置」标签页
2. 在「模型与服务器」区设置 `llama-server` 的路径和模型文件路径（或设置模型目录启用 Router 模式）
3. 在「功能开关」区根据需要启用 Vision、Thinking、Tool Calling
4. 点击「保存配置」后点击「启动服务器」
5. 等待状态栏显示绿色的「服务器: 运行中」
6. 切换到「聊天」标签页，开始对话

### Router 模式（动态模型管理）

设置「模型目录」并留空「模型文件」，服务器以 Router 模式启动：

- 顶部工具栏下拉菜单可查看所有可用模型及其加载状态
- 点击「加载」/「卸载」按钮动态管理模型，无需重启服务器
- 目录递归扫描 GGUF 文件（最深 4 层），自动检测 API 中的模型状态

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--server-path` | llama-server 可执行文件路径 | 自动检测 |
| `--model-path` | GGUF 模型文件路径 | — |
| `--mmproj-path` | mmproj 视觉投影器路径 | — |
| `--port` | 服务器端口号 | 8080 |
| `--host` | 服务器监听地址 | 127.0.0.1 |

## 参数配置面板

参数设置标签页包含以下 10 个分类，覆盖 llama-server 的所有 CLI 参数：

| 分类 | 主要参数 |
|------|----------|
| **模型与服务器** | 服务器路径、模型文件、mmproj 投影器、监听地址 (127.0.0.1/0.0.0.0)、服务端口、API 密钥、模型目录 (Router 模式)、**额外 PATH (GCC 运行时 DLL 目录)** |
| **自定义命令** | 启用后可完全自定义启动命令，覆盖所有参数 — 适合高级场景和特殊参数组合 |
| **功能开关** | 启用视觉、启用思考/推理、启用工具调用、Jinja 模板 |
| **思考/推理设置** | 推理格式 (deepseek/auto/none)、推理模式、推理预算 |
| **采样参数** | Temperature、Top-P、Top-K、最大 Token、上下文长度 (最大 1,048,576)、GPU 层数、线程数、重复惩罚、随机种子 |
| **性能设置** | 批处理大小、微批处理、Flash Attention、KV 缓存量化类型（含 TurboQuant turbo* 系列）、mlock、no-mmap |
| **GPU 设置** | 计算设备、多 GPU 分片模式、张量分片比例、主 GPU、KV 卸载、MoE CPU 执行 |
| **服务器功能** | Embeddings、Reranking、Metrics、Props、Slots 端点、连续批处理、HTTP 线程、并行槽位、超时 |
| **缓存与上下文** | 提示词缓存、上下文移位、缓存复用、缓存内存上限、空闲 slot 缓存 |
| **模型加载** | 模型下载 URL、HF 仓库/文件/Token、模型别名、LoRA 适配器 |
| **推测解码** | 推测类型 (none/dflash/copyspec/draft-mtp/draft-eagle3/ngram-*)、草稿 Token 范围、草稿模型、草稿 GPU 层数、接受阈值 |

所有参数控件都带有**悬浮提示**（Tooltip），悬停即可查看中文/英文说明。

## 高级加速特性

### TurboQuant — KV Cache 极致量化

将 Key-Value 缓存压缩至 2-3 bit，同等显存下上下文扩大 3-7 倍。需 TurboQuant fork 的 llama-server。

- **推荐配置**：K = `turbo3_tcq` V = `turbo3_tcq`（3.25 bit，近乎无损）
- **极限配置**：K = `turbo3` V = `turbo2_tcq`（约 5× 压缩）
- 必须在「性能参数」中启用 Flash Attention

### DFlash — 投机解码加速

Draft 模型读取目标模型的隐藏状态，一次预测多个 token，结构化生成（代码/JSON）可达 2-4× 加速。无需配置单独的 draft 模型。

### CopySpec — 免模型投机解码

通过滚动哈希匹配已生成文本的后缀实现推测解码，无需额外草稿模型。适合测试/模板等结构化重复场景。

以上特性需使用对应 fork 的 `llama-server`，在服务器日志标签页中点击「显示高级特性说明」可查看详细用法。

## 工具调用（Function Calling）

在聊天标签页的「工具定义」区域可以可视化地添加函数定义：

1. 点击「+ 添加工具」
2. 填写工具名称、描述、JSON Schema 参数
3. 在对话中，如果模型判断需要调用工具，会自动触发
4. 模型会返回调用信息，在下方输入执行结果后点击「提交并继续对话」

示例工具定义（天气查询）：

```json
{
  "type": "object",
  "properties": {
    "city": {
      "type": "string",
      "description": "城市名称"
    }
  },
  "required": ["city"]
}
```

## 项目结构

```
llama_gui/
├── llama_gui.py              # 入口脚本（CLI 参数解析 + 启动 GUI）
├── requirements.txt           # Python 依赖
├── README.md
├── .gitignore
└── llama_gui/                # 主包
    ├── __init__.py
    ├── __main__.py            # python -m 入口
    ├── app.py                 # 主应用程序（窗口、服务器生命周期、聊天逻辑、模型管理）
    ├── server_manager.py      # llama-server 子进程管理（启动、健康检查、Router 模式、进程终止）
    ├── api_client.py          # OpenAI 兼容 API 客户端（SSE 流式）
    ├── chat_display.py        # 聊天消息渲染显示组件
    ├── ui_chat.py             # 聊天标签页 UI
    ├── ui_params.py           # 参数设置标签页 UI（10 个配置分区，含 Load/Unload 按钮）
    ├── ui_log.py              # 服务器日志标签页 UI（含高级加速特性信息面板）
    ├── config.py              # 配置加载/保存/迁移
    ├── locale.py              # 中英双语字符串管理（观察者模式）
    ├── tooltip.py             # 悬浮提示组件
    └── requirements.txt       # Python 依赖声明
```

### 架构说明

```
┌─────────────┐    HTTP SSE    ┌──────────────────┐
│  llama_gui   │ ◄──────────── │   llama-server    │
│  (Tkinter)   │               │   (子进程)         │
│              │  管理/日志    │                   │
│              │ ────────────► │   /v1/chat/       │
│              │               │   completions     │
│              │               │   /health         │
│              │               │   /slots          │
└─────────────┘               └──────────────────┘
```

- **app.py** 是顶层协调器，管理服务器生命周期、模型加载/卸载、以及聊天流程
- **server_manager.py** 负责 llama-server 子进程的启动、健康检查、日志捕获和停止（含多级 Windows 进程树终止）
- **api_client.py** 封装 OpenAI 兼容的 HTTP + SSE 流式请求
- **locale.py** 通过观察者模式实现所有 UI 组件的中英文实时切换

## 配置存储

配置保存在 `~/.llama_gui_config.json`，退出时自动保存，启动时自动加载。旧版本 `llama_cli_path` 键名会自动迁移到 `server_path`。

## 依赖

- **Python**: 3.9+
- **requests**: >= 2.20.0（HTTP 客户端）
- **llama.cpp**: 需自行编译，GUI 本身不包含 llama.cpp

GUI 仅使用 Python 标准库中的 `tkinter` 构建，无需额外 GUI 框架。

---

## English

A Tkinter-based desktop GUI for managing and chatting with local LLMs via [llama.cpp](https://github.com/ggerganov/llama.cpp)'s OpenAI-compatible API server. Supports vision, chain-of-thought reasoning, and function calling — with full bilingual Chinese/English UI.

### Quick Start

```bash
pip install -r requirements.txt
python llama_gui.py --server-path ./llama-server --model-path ./model.gguf
```

### Key Features

- **One-click server lifecycle**: Start/stop/restart llama-server with automatic health checks and atexit safety net
- **Model Router mode**: Set models directory for router mode — load/unload models at runtime without server restart
- **Model management**: Dropdown toolbar to select active model, load/unload buttons in config panel
- **OpenAI-compatible streaming chat**: SSE-based `/v1/chat/completions` with real-time token display
- **Vision support**: Upload images for multimodal models (requires mmproj projector)
- **Thinking/Reasoning**: Streaming display of model's chain-of-thought (supports DeepSeek format)
- **Tool Calling**: Visual editor for defining function schemas, interactive result submission
- **10 parameter sections**: All llama-server CLI flags with hover tooltips — including TurboQuant, DFlash, CopySpec
- **Advanced feature info panel**: Built-in reference for TurboQuant, DFlash, CopySpec in the log tab
- **Bilingual UI**: Toggle between Chinese and English with a single click
- **Configuration persistence**: Auto-save/load to `~/.llama_gui_config.json`

### Additional Features

| Feature | Description |
|---------|-------------|
| **TurboQuant** | Extreme KV cache quantization (2-3 bit, 3-7× context, requires fork) |
| **DFlash** | Speculative decoding via hidden-state reading, 2-4× on structured output (requires fork) |
| **CopySpec** | Model-free speculation via rolling-hash suffix matching |
| **Server host** | Choose 127.0.0.1 (localhost) or 0.0.0.0 (LAN accessible) |
| **Extended context** | Up to 1,048,576 tokens context size |
| **Process management** | Multi-level Windows process tree termination with fallbacks |

### Project Structure

See the Chinese section above for the file tree and architecture diagram.

### Requirements

- Python 3.9+
- `pip install -r requirements.txt`
- Compiled `llama-server` binary from llama.cpp
- A GGUF format model file

### License

MIT
