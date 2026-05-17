"""
Bilingual locale system. All UI strings live here.
Call L(key, *fmt_args) to get the current-language string.
Toggle with Locale.toggle() — all registered widgets rebuild automatically.
"""

from __future__ import annotations

_current_lang = "zh"
_listeners: list = []

STRINGS: dict[str, dict[str, str]] = {
    # ── app.py ─────────────────────────────────────────────
    "window_title":          {"zh": "Llama.cpp 图形化管理工具",    "en": "Llama.cpp GUI - OpenAI Compatible"},
    # Model management
    "load_model_btn":         {"zh": "加载模型",                  "en": "Load Model"},
    "unload_model_btn":       {"zh": "卸载模型",                  "en": "Unload Model"},
    "refresh_models_btn":     {"zh": "刷新列表",                  "en": "Refresh"},
    "no_model_loaded":        {"zh": "未加载模型",                "en": "No model loaded"},
    "model_loaded":           {"zh": "已加载: {}",                 "en": "Loaded: {}"},
    "loading_model":          {"zh": "加载中: {}...",              "en": "Loading: {}..."},
    "unloading_model":        {"zh": "卸载中: {}...",              "en": "Unloading: {}..."},
    "model_load_failed":      {"zh": "加载失败: {}",               "en": "Load failed: {}"},
    "model_unload_failed":    {"zh": "卸载失败: {}",               "en": "Unload failed: {}"},
    "no_models_available":    {"zh": "模型目录无可用文件",         "en": "No models available"},
    "err_no_model_selected":  {"zh": "请先从下拉列表中选择一个模型。", "en": "Select a model from the dropdown first."},
    "model_unloaded":         {"zh": "已卸载: {}",                 "en": "Unloaded: {}"},
    "loading_model_list":     {"zh": "获取模型列表中...",          "en": "Fetching model list..."},
    "server_stopped":        {"zh": "服务器: 已停止",              "en": "Server: Stopped"},
    "server_stopping":       {"zh": "服务器: 正在停止...",         "en": "Server: Stopping..."},
    "server_starting":       {"zh": "服务器: 启动中...",           "en": "Server: Starting..."},
    "server_running":        {"zh": "服务器: 运行中 {}",            "en": "Server: Running on {}"},
    "server_failed":         {"zh": "服务器: 启动失败",            "en": "Server: Failed to start"},
    "start_server":          {"zh": "启动服务器",                  "en": "Start Server"},
    "stop_server":           {"zh": "停止服务器",                  "en": "Stop Server"},
    "model_label":           {"zh": "模型:",                       "en": "Model:"},
    "port_label":            {"zh": "端口:",                       "en": "Port:"},
    "err_no_server_path":    {"zh": "未设置服务器路径。\n请在「参数设置」选项卡中指定 llama-server.exe 的位置。",
                              "en": "Server path not set.\nPlease set it in the Parameters tab."},
    "err_no_model_path":     {"zh": "未设置模型文件路径。",         "en": "Model path not set."},
    "err_server_start":      {"zh": "服务器启动失败。最后输出:\n\n", "en": "Server failed to start. Last output:\n\n"},
    "connected_status":      {"zh": "已连接 {}",                   "en": "Connected to {}"},
    "server_stopped_status": {"zh": "服务器已停止",                "en": "Server stopped"},
    "not_ready_warn":        {"zh": "服务器尚未启动，请先点击「启动服务器」。",
                              "en": "Server is not running. Start it first."},
    "vision_warn_msg":       {"zh": ("视觉功能未启用。服务器启动时未加载 mmproj 投影器。\n\n"
                                     "解决方法: 前往「参数设置」选项卡，勾选「启用视觉」,\n"
                                     "确认 mmproj 投影器路径正确，然后点击「应用并重启服务器」。"),
                              "en": ("Vision is not enabled. The server was started without --mmproj.\n\n"
                                     "To fix: go to Parameters tab, check 'Enable Vision',\n"
                                     "verify the mmproj path, and click 'Apply & Restart Server'.")},
    "vision_warn_title":     {"zh": "视觉未启用",                  "en": "Vision Not Enabled"},
    "vision_send_anyway":    {"zh": "仍然发送? (很可能会失败)",     "en": "Send anyway? (will likely fail)"},
    "mmproj_hint":           {"zh": ("\n\n提示: 在「参数设置」中启用视觉、设置 mmproj 路径，\n"
                                     "然后点击「应用并重启服务器」。"),
                              "en": ("\n\nHint: Enable Vision in Parameters tab, set the mmproj path,\n"
                                     "and restart the server with 'Apply & Restart Server'.")},
    "config_saved":          {"zh": "已保存",                      "en": "Saved"},
    "config_title":          {"zh": "配置",                        "en": "Config"},
    "tab_chat":              {"zh": "聊天",                        "en": "Chat"},
    "tab_params":            {"zh": "参数设置",                    "en": "Parameters"},
    "tab_log":               {"zh": "服务器日志",                  "en": "Server Log"},

    # ── ui_chat.py ─────────────────────────────────────────
    "not_started":           {"zh": "服务器未启动",                "en": "Server not started"},
    "copy_api_url":          {"zh": "复制 API 地址",              "en": "Copy API URL"},
    "copied_status":         {"zh": "已复制: {}",                  "en": "Copied: {}"},
    "system_prompt_label":   {"zh": "系统提示词 (System Prompt):", "en": "System Prompt:"},
    "attach_images":         {"zh": "添加图片",                    "en": "Attach Image(s)"},
    "clear_images":          {"zh": "清除图片",                    "en": "Clear Images"},
    "tool_frame_label":      {"zh": "工具定义 (Tool Calling)",     "en": "Tools"},
    "add_tool":              {"zh": "+ 添加工具",                  "en": "+ Add Tool"},
    "clear_all_tools":       {"zh": "全部清除",                    "en": "Clear All"},
    "send_btn":              {"zh": "发送 (Ctrl+Enter)",           "en": "Send (Ctrl+Enter)"},
    "stop_btn":              {"zh": "停止生成",                    "en": "Stop"},
    "clear_chat_btn":        {"zh": "清空对话",                    "en": "Clear Chat"},
    "tool_result_label":     {"zh": "工具调用结果",                "en": "Tool Call Result"},
    "tool_called_msg":       {"zh": "模型调用了: {} — 请在下方输入执行结果:",
                              "en": "Model called: {} — Paste the result below:"},
    "submit_continue":       {"zh": "提交并继续对话",              "en": "Submit & Continue"},
    "cancel_btn":            {"zh": "取消",                        "en": "Cancel"},
    "tool_name_label":       {"zh": "名称:",                       "en": "Name:"},
    "tool_desc_label":       {"zh": "描述:",                       "en": "Desc:"},
    "tool_params_label":     {"zh": "参数 JSON:",                 "en": "Params JSON:"},
    "select_images_title":   {"zh": "选择图片",                    "en": "Select Images"},
    "image_filetypes":       {"zh": "图片文件",                    "en": "Images"},
    "all_files":             {"zh": "所有文件",                    "en": "All"},

    # ── chat_display.py ────────────────────────────────────
    "you_label":             {"zh": "你",                          "en": "You"},
    "assistant_label":       {"zh": "助手",                        "en": "Assistant"},
    "thinking_label":        {"zh": "[思考中]",                    "en": "[Thinking]"},
    "tool_label":            {"zh": "[工具: {}]",                  "en": "[Tool: {}]"},
    "call_id_label":         {"zh": "调用ID: {}",                  "en": "call_id: {}"},
    "result_label":          {"zh": "→ 结果:",                     "en": "→ Result:"},
    "error_label":           {"zh": "[错误: {}]",                  "en": "[Error: {}]"},
    "image_label":           {"zh": "[图片: {}]",                  "en": "[Image: {}]"},

    # ── ui_log.py ──────────────────────────────────────────
    "log_title":             {"zh": "服务器输出 (stdout/stderr):",  "en": "Server stdout/stderr:"},
    "auto_scroll":           {"zh": "自动滚动",                    "en": "Auto-scroll"},
    "clear_log":             {"zh": "清空",                        "en": "Clear"},

    # ── ui_params.py ───────────────────────────────────────
    "params_browse":         {"zh": "浏览",                        "en": "Browse"},
    "params_scan_devices":   {"zh": "扫描设备",                    "en": "Scan"},
    "scan_devices_title":    {"zh": "可用计算设备",                "en": "Available Devices"},
    "scan_devices_none":     {"zh": "未检测到设备。\n请确认 llama-server 路径正确且已编译对应后端。",
                              "en": "No devices found.\nVerify the server path is correct and the backend is compiled."},
    "scan_devices_err":      {"zh": "扫描失败:\n{}",               "en": "Scan failed:\n{}"},
    "params_save":           {"zh": "保存配置",                    "en": "Save Config"},
    "params_restart":        {"zh": "应用并重启服务器",            "en": "Apply & Restart Server"},
    "params_select_exe":     {"zh": "选择 llama-server 可执行文件", "en": "Select llama-server executable"},
    "params_select_model":   {"zh": "选择 GGUF 模型文件",          "en": "Select GGUF Model"},
    "params_select_mmproj":  {"zh": "选择 mmproj 投影器文件",     "en": "Select Vision Projector"},
    # Section headings
    "sect_model":            {"zh": "▼ 模型与服务器",              "en": "▼ Model & Server"},
    "sect_capabilities":     {"zh": "▼ 功能开关",                  "en": "▼ Capabilities"},
    "sect_thinking":         {"zh": "▼ 思考/推理设置",            "en": "▼ Thinking Settings"},
    "sect_sampling":         {"zh": "▼ 采样参数",                  "en": "▼ Sampling"},
    "sect_performance":      {"zh": "▼ 性能设置",                  "en": "▼ Performance"},
    "sect_gpu":              {"zh": "▼ GPU 设置",                  "en": "▼ GPU"},
    "sect_server_features":  {"zh": "▼ 服务器功能",                "en": "▼ Server Features"},
    "sect_cache":            {"zh": "▼ 缓存与上下文",              "en": "▼ Cache & Context"},
    "sect_model_loading":    {"zh": "▼ 模型加载",                  "en": "▼ Model Loading"},
    "sect_speculative":      {"zh": "▼ 推测解码",                  "en": "▼ Speculative Decoding"},
    "sect_command":          {"zh": "▼ 自定义命令",                  "en": "▼ Custom Command"},
    "lbl_use_custom_cmd":    {"zh": "启用自定义命令（覆盖上述所有参数）", "en": "Use custom command (overrides all params above)"},
    "tip_custom_cmd":        {"zh": "勾选后可直接修改下方命令行，启动时将使用自定义命令", "en": "Enables editing the command line below; custom command will be used to start the server"},
    "params_preview_cmd":    {"zh": "刷新预览",                    "en": "Refresh Preview"},
    "lbl_extra_path":        {"zh": "额外 PATH (GCC 运行时等):",   "en": "Extra PATH (GCC runtime etc.):"},
    "tip_extra_path":        {"zh": "添加到 PATH 最前面的目录，用于加载额外的 DLL 运行时库。例如 WinLibs 的 mingw64/bin", "en": "Directories to prepend to PATH, for loading extra DLL runtimes (e.g. WinLibs mingw64/bin)"},
    # Parameter labels
    "lbl_server_path":       {"zh": "服务器路径:",                  "en": "Server Path:"},
    "lbl_model_path":        {"zh": "模型文件:",                    "en": "Model Path:"},
    "lbl_mmproj_path":       {"zh": "mmproj 投影器:",              "en": "mmproj Path:"},
    "lbl_server_host":       {"zh": "监听地址:",                    "en": "Listen Host:"},
    "lbl_server_port":       {"zh": "服务端口:",                    "en": "Server Port:"},
    "lbl_models_dir":        {"zh": "模型目录 (Router 模式):",     "en": "Models Directory (Router):"},
    "lbl_autoload":          {"zh": "收到请求时自动加载模型",     "en": "Auto-load model on first request"},
    "lbl_api_key":           {"zh": "API 密钥:",                   "en": "API Key:"},
    "lbl_vision":            {"zh": "启用视觉（需要加载 mmproj 投影器）", "en": "Enable Vision (requires mmproj)"},
    "lbl_thinking":          {"zh": "启用思考/推理（需要 --jinja）", "en": "Enable Thinking (requires --jinja)"},
    "lbl_tool_calling":      {"zh": "启用工具调用（需要 --jinja）", "en": "Enable Tool Calling (requires --jinja)"},
    "lbl_use_jinja":         {"zh": "使用 Jinja 模板引擎",          "en": "Use Jinja Templates"},
    "lbl_reasoning_format":  {"zh": "推理格式:",                    "en": "Reasoning Format:"},
    "lbl_reasoning_mode":    {"zh": "推理模式:",                    "en": "Reasoning Mode:"},
    "lbl_reasoning_budget":  {"zh": "推理预算（-1=无限制）:",       "en": "Reasoning Budget (-1=unlimited):"},
    "lbl_temperature":       {"zh": "温度 Temperature:",            "en": "Temperature:"},
    "lbl_top_p":             {"zh": "核采样 Top-P:",               "en": "Top-P:"},
    "lbl_top_k":             {"zh": "Top-K:",                      "en": "Top-K:"},
    "lbl_max_tokens":        {"zh": "最大输出 Token:",             "en": "Max Tokens:"},
    "lbl_context_size":      {"zh": "上下文长度:",                  "en": "Context Size:"},
    "lbl_ngl":               {"zh": "GPU 层数 ngl:",               "en": "GPU Layers (ngl):"},
    "lbl_threads":           {"zh": "线程数:",                      "en": "Threads:"},
    "lbl_repeat_penalty":    {"zh": "重复惩罚:",                    "en": "Repeat Penalty:"},
    "lbl_seed":              {"zh": "随机种子（-1=随机）:",        "en": "Seed (-1=random):"},
    "lbl_batch_size":        {"zh": "批处理大小:",                  "en": "Batch Size:"},
    "lbl_ubatch_size":       {"zh": "微批处理大小:",                "en": "Micro-Batch Size:"},
    "lbl_flash_attn":        {"zh": "Flash Attention:",           "en": "Flash Attention:"},
    "lbl_cache_type_k":      {"zh": "KV 缓存 K 类型:",             "en": "KV Cache K Type:"},
    "lbl_cache_type_v":      {"zh": "KV 缓存 V 类型:",             "en": "KV Cache V Type:"},
    "lbl_mlock":             {"zh": "锁定模型到物理内存 mlock",     "en": "Lock Model in RAM (mlock)"},
    "lbl_no_mmap":           {"zh": "禁用内存映射 --no-mmap",      "en": "Disable Memory Map (--no-mmap)"},
    "lbl_device":            {"zh": "计算设备:",                    "en": "Device:"},
    "lbl_split_mode":        {"zh": "多 GPU 分片模式:",            "en": "Split Mode:"},
    "lbl_tensor_split":      {"zh": "张量分片比例:",               "en": "Tensor Split:"},
    "lbl_main_gpu":          {"zh": "主 GPU 编号:",                "en": "Main GPU:"},
    "lbl_kv_offload":        {"zh": "KV 缓存 GPU 卸载",            "en": "KV Cache GPU Offload"},
    "lbl_cpu_moe":           {"zh": "MoE 专家层 CPU 执行",         "en": "MoE CPU-only"},
    "lbl_embedding":         {"zh": "启用 /v1/embeddings 文本嵌入", "en": "Enable /v1/embeddings"},
    "lbl_reranking":         {"zh": "启用 /v1/rerank 重排序",      "en": "Enable /v1/rerank"},
    "lbl_metrics":           {"zh": "启用 /metrics Prometheus 指标", "en": "Enable /metrics (Prometheus)"},
    "lbl_props":             {"zh": "启用 /props 运行时配置",       "en": "Enable /props (runtime config)"},
    "lbl_slots_endpoint":    {"zh": "启用 /slots 端点",            "en": "Enable /slots endpoint"},
    "lbl_cont_batching":     {"zh": "连续批处理",                   "en": "Continuous Batching"},
    "lbl_threads_http":      {"zh": "HTTP 线程数:",                "en": "HTTP Threads:"},
    "lbl_parallel_slots":    {"zh": "并行槽位数:",                  "en": "Parallel Slots:"},
    "lbl_server_timeout":    {"zh": "请求超时（秒）:",             "en": "Timeout (sec):"},
    "lbl_cache_prompt":      {"zh": "提示词缓存",                   "en": "Prompt Caching"},
    "lbl_context_shift":     {"zh": "上下文移位",                   "en": "Context Shift"},
    "lbl_cache_reuse":       {"zh": "缓存复用最小块（token）:",     "en": "Cache Reuse (min chunk):"},
    "lbl_cache_ram":         {"zh": "缓存内存上限 MiB（-1=无限制）:", "en": "Cache RAM MiB (-1=unlimited):"},
    "lbl_no_cache_idle":     {"zh": "空闲 slot 不使用缓存",         "en": "No Cache Idle Slots"},
    "lbl_model_url":         {"zh": "模型下载 URL:",               "en": "Model URL:"},
    "lbl_hf_repo":           {"zh": "HuggingFace 仓库:",           "en": "HF Repo:"},
    "lbl_hf_file":           {"zh": "HuggingFace 文件:",           "en": "HF File:"},
    "lbl_hf_token":          {"zh": "HuggingFace Token:",         "en": "HF Token:"},
    "lbl_model_alias":       {"zh": "模型别名:",                    "en": "Model Alias:"},
    "lbl_lora":              {"zh": "LoRA 适配器:",                "en": "LoRA Adapter:"},
    "lbl_spec_type":         {"zh": "推测类型:",                    "en": "Spec Type:"},
    "lbl_draft_n_max":       {"zh": "草稿最大 Token 数:",         "en": "Draft N Max:"},
    "lbl_draft_n_min":       {"zh": "草稿最小 Token 数:",         "en": "Draft N Min:"},
    "lbl_model_draft":       {"zh": "草稿模型:",                    "en": "Draft Model:"},
    "lbl_draft_ngl":         {"zh": "草稿 GPU 层数（-1=自动）:",  "en": "Draft GPU Layers (-1=auto):"},
    "lbl_draft_p_min":       {"zh": "草稿接受阈值 P-min:",         "en": "Draft P Min:"},
    # Tooltips for all parameter controls
    "tip_server_path":       {"zh": "llama-server.exe 可执行文件的路径，GUI 启动/停止的就是这个程序",
                              "en": "Path to the llama-server executable binary"},
    "tip_model_path":        {"zh": "GGUF 格式的模型文件路径，这是要加载到显存/内存中推理的模型",
                              "en": "Path to the GGUF model file to load for inference"},
    "tip_mmproj_path":       {"zh": "多模态视觉投影器文件，加载后才能理解图像输入。需配合下方「启用视觉」一起使用",
                              "en": "Multimodal vision projector file. Required for image understanding. Use with 'Enable Vision'"},
    "tip_server_host":       {"zh": "127.0.0.1 = 仅本机访问 | 0.0.0.0 = 局域网内设备均可访问",
                              "en": "127.0.0.1 = localhost only | 0.0.0.0 = accessible from LAN devices"},
    "tip_server_port":       {"zh": "服务器 HTTP 监听端口号，外部通过 http://IP:端口 访问 API",
                              "en": "HTTP port the server listens on. API accessible at http://host:port"},
    "tip_models_dir":        {"zh": "存放 GGUF 模型文件的目录（含子目录）。设置后服务器以 Router 模式启动，可在运行中加载/卸载模型。model_path 为空时生效",
                              "en": "Directory with GGUF files (scans subdirectories). Server starts in Router mode for dynamic model load/unload. Takes effect when model_path is empty"},
    "tip_autoload":          {"zh": "勾选后首次请求自动加载模型。取消则添加 --no-models-autoload，需手动点击「加载模型」",
                              "en": "When checked, the first request auto-loads a model. Uncheck to require manual 'Load Model'"},
    "tip_api_key":           {"zh": "设置后客户端请求需在 Authorization 头中携带 Bearer 密钥才能调用 API。留空则不鉴权",
                              "en": "Optional API key. If set, requests must include Authorization: Bearer <key> header"},
    "tip_vision":            {"zh": "勾选后服务器才会加载视觉投影器，模型就能理解输入中的图片。需先在上方指定 mmproj 路径",
                              "en": "Load the vision projector so the model can understand image inputs. Requires mmproj path set above"},
    "tip_thinking":          {"zh": "勾选后模型会在回答前先进行内部推理思考，输出中包含 reasoning_content 字段。需要启用 Jinja 模板",
                              "en": "Enable chain-of-thought reasoning. Model outputs reasoning_content before final answer. Requires --jinja"},
    "tip_tool_calling":      {"zh": "勾选后模型支持 function calling，可定义工具让模型自动调用。需要启用 Jinja 模板",
                              "en": "Enable function/tool calling. Model can invoke defined tools. Requires --jinja"},
    "tip_use_jinja":         {"zh": "Jinja 负责把对话历史渲染成模型能理解的 prompt 格式。思考/工具调用等功能依赖它，建议保持开启",
                              "en": "Use Jinja template engine for chat formatting. Required for thinking and tool calling"},
    "tip_reasoning_format":  {"zh": "deepseek=DeepSeek 风格推理格式，auto=模型自选，none=无特殊格式",
                              "en": "Reasoning output format: deepseek (DeepSeek style), auto, or none"},
    "tip_reasoning_mode":    {"zh": "auto=由模型自行决定是否推理，on=强制每次推理，off=关闭所有推理",
                              "en": "Reasoning mode: auto (model decides), on (always), off (disabled)"},
    "tip_reasoning_budget":  {"zh": "推理时的最大 token 数上限。-1 表示不限制，值越大模型思考的空间越多",
                              "en": "Maximum tokens for reasoning. -1 = unlimited. Higher values give more thinking space"},
    "tip_temperature":       {"zh": "控制输出的随机程度。0=确定性强/适合代码，2=非常随机/适合创意写作。默认 0.7",
                              "en": "Controls randomness. 0 = deterministic (good for code), 2 = very random (creative). Default 0.7"},
    "tip_top_p":             {"zh": "核采样阈值，只从累计概率达到 P 的 token 中采样。越小越保守。默认 0.9",
                              "en": "Nucleus sampling threshold. Only tokens with cumulative probability up to P are considered. Default 0.9"},
    "tip_top_k":             {"zh": "每步只保留概率最高的 K 个 token 供采样，过滤掉低概率选项。默认 40",
                              "en": "Only sample from top K tokens by probability. Filters low-probability options. Default 40"},
    "tip_max_tokens":        {"zh": "单次回复最多生成的 token 数，防止回答过长超时或越界",
                              "en": "Maximum tokens to generate in a single response"},
    "tip_context_size":      {"zh": "模型能同时处理的上下文最大 token 数量（提示词+对话历史+回复），超过会被截断",
                              "en": "Maximum context size in tokens (prompt + history + response). Overflow gets truncated"},
    "tip_ngl":               {"zh": "卸载到 GPU 的模型层数。0=纯 CPU，越大越吃显存但推理越快。设为 999 一般表示全卸载",
                              "en": "Number of layers to offload to GPU. 0 = CPU only, 999 = all layers"},
    "tip_threads":           {"zh": "CPU 推理时使用的线程数，建议设为 CPU 核心数。GPU 全卸载时可降低",
                              "en": "Number of CPU threads for inference. Set to CPU core count. Reduce when using full GPU offload"},
    "tip_repeat_penalty":    {"zh": "抑制模型重复相同内容的惩罚系数。1.0=不惩罚，>1 惩罚重复。默认 1.1",
                              "en": "Penalty for repeating text. 1.0 = no penalty, > 1 discourages repetition. Default 1.1"},
    "tip_seed":              {"zh": "设为固定值可让每次输出完全相同（温度=0 时有效），-1 表示每次随机生成种子",
                              "en": "Fixed seed for reproducible output (works with temp=0). -1 = random seed each time"},
    "tip_batch_size":        {"zh": "每次推理同时处理的 token 数。越大吞吐越高但内存占用也越大，建议 2048",
                              "en": "Tokens processed per batch. Higher = more throughput but more memory. Recommended 2048"},
    "tip_ubatch_size":       {"zh": "微批处理粒度，影响流水线并行效率。通常设为批处理大小的 1/4 左右",
                              "en": "Micro-batch size for pipeline parallelism. Typically ~1/4 of batch size"},
    "tip_flash_attn":        {"zh": "Flash Attention 加速技术：auto=自动检测 GPU 是否支持，on=强制开启，off=关闭",
                              "en": "Flash Attention acceleration: auto = detect, on = force, off = disable"},
    "tip_cache_type_k":      {"zh": "K 向量缓存量化。标准: f16/q8_0/q4_0/q2_K | TurboQuant(需fork): turbo4=4.1bit近乎无损, turbo3_tcq=3.25bit推荐, turbo3=3.1bit激进, turbo2_tcq=2.25bit极限, turbo2=2.1bit仅V向量。留空=跟随模型默认",
                              "en": "K cache quantization. Standard: f16/q8_0/q4_0/q2_K | TurboQuant(needs fork): turbo4=4.1bit near-lossless, turbo3_tcq=3.25bit recommended, turbo3=3.1bit aggressive, turbo2_tcq=2.25bit extreme, turbo2=2.1bit V-only. Empty=model default"},
    "tip_cache_type_v":      {"zh": "V 向量缓存量化。TurboQuant 类型同上。K 对精度更敏感，可先用 turbo3_tcq 测 K，再激进降 V",
                              "en": "V cache quantization. TurboQuant types same as above. K is more precision-sensitive; try turbo3_tcq on K first, then be aggressive on V"},
    "tip_mlock":             {"zh": "用 mlock 系统调用把模型固定在 RAM 中，防止操作系统因内存压力将模型换出到磁盘",
                              "en": "Use mlock to lock model in physical RAM, preventing OS from swapping it to disk"},
    "tip_no_mmap":           {"zh": "默认通过 mmap 映射文件直接读模型（省内存），勾选后改为把模型完整复制到内存（更稳但更吃内存）",
                              "en": "Disable memory-mapped loading. Copies model to RAM instead (more stable, uses more memory)"},
    "tip_device":            {"zh": "指定推理后端，格式为<后端><编号>，如 CUDA0、VULKAN0、Metal、CPU。留空自动检测。点击「扫描设备」自动探测",
                              "en": "Compute device in <backend><number> format: CUDA0, VULKAN0, Metal, CPU. Empty = auto-detect. Click 'Scan' to list"},
    "tip_split_mode":        {"zh": "多 GPU 时的模型分配策略：layer=按层分配，row=按矩阵行分配，tensor=按张量分配，none=不分片只用一个 GPU",
                              "en": "Multi-GPU split strategy: layer, row, tensor, or none (single GPU)"},
    "tip_tensor_split":      {"zh": "多 GPU 的显存分配比例，如 \"3,2\" 表示 GPU 0 占 3/5、GPU 1 占 2/5。留空=平均分配",
                              "en": "Multi-GPU VRAM split ratio, e.g. \"3,2\" means GPU 0 gets 3/5. Empty = even split"},
    "tip_main_gpu":          {"zh": "多 GPU 时指定哪块 GPU 作为主卡承载输入/输出 embedding 等关键操作",
                              "en": "Which GPU is the primary device for embeddings and key operations"},
    "tip_kv_offload":        {"zh": "把注意力机制的 KV 键值缓存也放到 GPU 显存中。利于速度但更吃显存。默认开启",
                              "en": "Offload KV cache to GPU. Faster but uses more VRAM. Enabled by default"},
    "tip_cpu_moe":           {"zh": "对混合专家模型，把专家前馈层放在 CPU 执行以节省显存。速度会下降，适合显存不够的情况",
                              "en": "Run MoE expert layers on CPU to save VRAM. Slower but fits in less GPU memory"},
    "tip_embedding":         {"zh": "开启 OpenAI 兼容的 embeddings API，可以把文本转换为向量，用于语义搜索/RAG",
                              "en": "Enable /v1/embeddings endpoint for text-to-vector conversion (semantic search, RAG)"},
    "tip_reranking":         {"zh": "开启 rerank API，对搜索结果进行语义重排序，用于 RAG 流程优化",
                              "en": "Enable /v1/rerank endpoint for semantic re-ranking of search results"},
    "tip_metrics":           {"zh": "暴露 Prometheus 格式的监控指标端点，可用 Grafana 等工具采集查看服务运行状态",
                              "en": "Expose /metrics endpoint in Prometheus format for monitoring with Grafana"},
    "tip_props":             {"zh": "允许通过 HTTP API 在运行中动态修改部分服务器参数，无需重启",
                              "en": "Enable /props endpoint for runtime config changes without restart"},
    "tip_slots_endpoint":    {"zh": "暴露 slot 状态查询端点，可以看到当前有几个请求在处理、排队情况",
                              "en": "Enable /slots endpoint to view active request slots and queue status"},
    "tip_cont_batching":     {"zh": "允许在一个推理批次进行中不断添加新请求，大幅提升并发吞吐。默认开启",
                              "en": "Enable continuous batching for concurrent request processing. Enabled by default"},
    "tip_threads_http":      {"zh": "处理 HTTP 请求的线程数。0=自动根据 CPU 核心数设置，调大可提高并发连接数",
                              "en": "Number of HTTP server threads. 0 = auto (based on CPU cores)"},
    "tip_parallel_slots":    {"zh": "同时处理的最大请求数（推理 slot 数）。0=自动设为可用最大。超过了会排队等待",
                              "en": "Maximum concurrent inference slots. 0 = auto. Excess requests queue up"},
    "tip_server_timeout":    {"zh": "单个推理请求的超时时间。超时后服务器会断开连接。默认 600 秒",
                              "en": "Request timeout in seconds. Default 600 (10 minutes)"},
    "tip_cache_prompt":      {"zh": "缓存已处理过的提示词前缀，当多个请求有共同开头时可以直接复用，节省推理时间",
                              "en": "Cache processed prompt prefixes for reuse across requests with common prefixes"},
    "tip_context_shift":     {"zh": "当对话超上下文窗口时自动从开头截断旧内容为新内容腾空间，类似滑动窗口。默认开启",
                              "en": "Auto-shift context window when full, dropping oldest content. Like a sliding window"},
    "tip_cache_reuse":       {"zh": "要复用的缓存片段至少需要这么长（token 数）。0 表示不限制，设大一点可避免碎片化",
                              "en": "Minimum chunk size for cache reuse in tokens. 0 = no minimum. Larger = less fragmentation"},
    "tip_cache_ram":         {"zh": "所有 KV 缓存占用的最大内存量（MiB）。-1 表示不限制，超过会按 LRU 淘汰旧缓存",
                              "en": "Max memory for KV cache in MiB. -1 = unlimited. Evicts via LRU when exceeded"},
    "tip_no_cache_idle":     {"zh": "勾选后空闲 slot 不保留 KV 缓存，可释放一些显存/内存，但下次使用需要重新计算",
                              "en": "Free KV cache on idle slots to save memory. Next request must recompute"},
    "tip_model_url":         {"zh": "从 HTTP(s) URL 直接下载模型文件并启动。适合局域网或对象存储场景",
                              "en": "Download model from an HTTP(S) URL and start the server"},
    "tip_hf_repo":           {"zh": "Hugging Face 上的模型仓库名，如 meta-llama/Llama-3.2-1B-Instruct-GGUF",
                              "en": "Hugging Face repository name, e.g. meta-llama/Llama-3.2-1B-Instruct-GGUF"},
    "tip_hf_file":           {"zh": "HF 仓库中要下载的具体 GGUF 文件名，如 \"model-q4_k_m.gguf\"",
                              "en": "Specific GGUF file to download from the HF repo"},
    "tip_hf_token":          {"zh": "Hugging Face 访问令牌。下载需要权限的私有或受限模型时必须提供",
                              "en": "Hugging Face access token for private or gated models"},
    "tip_model_alias":       {"zh": "给模型起一个别名，API 返回的 model 字段会显示为这个名称。留空则用文件名",
                              "en": "Model alias for API responses. Empty = use filename"},
    "tip_lora":              {"zh": "LoRA 低秩适配器 GGUF 文件路径，用于在不改变基座模型的前提下微调模型行为",
                              "en": "LoRA adapter GGUF file path for fine-tuning behavior without changing the base model"},
    "tip_spec_type":         {"zh": "推测解码加速 | dflash=DFlash投机解码(需fork,2-4x结构化加速) | copyspec=基于后缀哈希的免模型投机 | draft-mtp=多Token预测 | draft-eagle3=Eagle3草稿 | ngram-*=N-gram匹配",
                              "en": "Speculative decoding | dflash=DFlash draft(needs fork,2-4x on code/JSON) | copyspec=suffix-hash model-free | draft-mtp=MTP | draft-eagle3=Eagle3 | ngram-*=N-gram"},
    "tip_draft_n_max":       {"zh": "草稿模型每次最多预测多少个 token。值越大可能加速越多，但被拒绝的也越多。默认 2",
                              "en": "Max tokens the draft model predicts per step. Higher = more speed but more rejections"},
    "tip_draft_n_min":       {"zh": "草稿模型每次最少预测几个 token。调大可减少草稿调用次数。默认 1",
                              "en": "Min tokens the draft model predicts. Higher = fewer draft calls. Default 1"},
    "tip_model_draft":       {"zh": "用于推测解码的小型草稿模型 GGUF 文件。应与主模型同架构/同词表。留空=使用 MTP 内置头",
                              "en": "Draft model GGUF for speculative decoding. Same architecture required. Empty = MTP built-in"},
    "tip_draft_ngl":         {"zh": "草稿模型的 GPU 卸载层数。建议全卸载到 GPU 以最大化草稿速度。-1 表示跟随主模型设置",
                              "en": "GPU layers for draft model. -1 = follow main model setting. Full offload recommended"},
    "tip_draft_p_min":       {"zh": "草稿 token 被接受的最低概率。提高此值=更保守=被拒绝少但加速少。默认 0.0 表示不设限",
                              "en": "Min probability threshold for accepting draft tokens. Higher = more conservative"},
    "params_filetype_exe":   {"zh": "可执行文件",                    "en": "Executable"},
    "params_filetype_gguf":  {"zh": "GGUF 模型",                    "en": "GGUF Model"},
    "params_filetype_all":   {"zh": "所有文件",                    "en": "All"},
    "params_filetype_ggufs": {"zh": "GGUF 文件",                    "en": "GGUF Files"},

    # ── server_manager.py ──────────────────────────────────
    "err_bin_not_found":     {"zh": "错误: 找不到服务器程序: {}",   "en": "Error: server binary not found: {}"},
    "err_model_not_found":   {"zh": "错误: 找不到模型文件: {}",     "en": "Error: model file not found: {}"},
    "log_bin_not_found":     {"zh": "[错误] 找不到文件: {}",        "en": "[ERROR] File not found: {}"},
    "log_model_not_found":   {"zh": "[错误] 找不到模型文件: {}",    "en": "[ERROR] Model file not found: {}"},
    "log_cmd":               {"zh": "[命令] {}",                    "en": "[CMD] {}"},
    "starting_server":       {"zh": "正在启动服务器...",           "en": "Starting server..."},
    "err_fnf_start":         {"zh": "[错误] 找不到服务器程序",      "en": "[ERROR] Server binary not found"},
    "err_fnf_status":        {"zh": "错误: 找不到服务器程序",       "en": "Error: server binary not found"},
    "err_start_failed":      {"zh": "[错误] 启动失败: {}",          "en": "[ERROR] Failed to start: {}"},
    "err_start_status":      {"zh": "错误: {}",                     "en": "Error: {}"},
    "server_stopped_mgr":    {"zh": "服务器已停止",                "en": "Server stopped"},
    "server_running_mgr":    {"zh": "服务器运行中 {}",              "en": "Server running on {}"},
    "server_exited":         {"zh": "服务器已退出，退出码 {}",      "en": "Server exited with code {}"},
    "server_timeout":        {"zh": "服务器启动超时",              "en": "Server start timed out"},
    "server_shutting_down":  {"zh": "正在发送关闭请求...",         "en": "Sending shutdown request..."},
    # Pre-built for log pattern matching
    "log_error_tag":         {"zh": "[错误]",                      "en": "[ERROR]"},
    "log_cmd_tag":           {"zh": "[命令]",                      "en": "[CMD]"},
    "log_ready_tag":         {"zh": "服务器运行中",                "en": "Server running on"},

    # ── Advanced feature info (log tab) ─────────────────────────
    "info_title":            {"zh": "💡 高级加速特性说明",
                              "en": "💡 Advanced Acceleration Features"},
    "info_turboquant":       {"zh": "TurboQuant / TCQ — KV Cache 极致量化\n"
                                    "  • 将 Key-Value 缓存压缩至 2-3 bit，同等显存下上下文扩大 3-7 倍\n"
                                    "  • 需要编译 TurboQuant fork 的 llama-server (如 BeeLlama.cpp、buun-llama-cpp)\n"
                                    "  • 用法：在「性能参数」→「KV 缓存类型」中选择 turbo* 系列\n"
                                    "  • 推荐：K=turbo3_tcq V=turbo3_tcq（3.25bit，近乎无损）\n"
                                    "  • 极限：K=turbo3 V=turbo2_tcq（~5x 压缩，仍有良好质量）\n"
                                    "  • 必须搭配 Flash Attention（--flash-attn on）使用以发挥完整性能",
                              "en": "TurboQuant / TCQ — Extreme KV Cache Quantization\n"
                                    "  • Compresses KV cache to 2-3 bits, 3-7× longer context in same VRAM\n"
                                    "  • Requires a TurboQuant-forked llama-server (e.g. BeeLlama.cpp, buun-llama-cpp)\n"
                                    "  • Usage: select turbo* types in Performance → KV Cache K/V Type\n"
                                    "  • Recommended: K=turbo3_tcq V=turbo3_tcq (3.25bit, near-lossless)\n"
                                    "  • Extreme: K=turbo3 V=turbo2_tcq (~5× compression, still good quality)\n"
                                    "  • Must pair with Flash Attention (--flash-attn on) for full performance"},
    "info_dflash":           {"zh": "DFlash — 投机解码加速\n"
                                    "  • Draft 模型读取目标模型的隐藏状态，一次预测多个 token，目标模型验证\n"
                                    "  • 结构化生成（代码/JSON/模板）可达 2-4× 加速\n"
                                    "  • 需要编译 DFlash fork 的 llama-server (如 BeeLlama.cpp、luce-spec)\n"
                                    "  • 用法：在「推测解码」→「推测类型」中选择 dflash\n"
                                    "  • DFlash draft 模型自动从目标模型读隐藏状态，无需单独配置 draft model\n"
                                    "  • 低熵任务（代码补全、单元测试）加速最明显；闲聊/创意写作收益较小",
                              "en": "DFlash — Speculative Decoding Acceleration\n"
                                    "  • Draft model reads target hidden states, predicts multiple tokens at once\n"
                                    "  • 2-4× speedup on structured generation (code, JSON, templates)\n"
                                    "  • Requires a DFlash-forked llama-server (e.g. BeeLlama.cpp, luce-spec)\n"
                                    "  • Usage: select 'dflash' in Speculative → Spec Type\n"
                                    "  • DFlash draft auto-reads target hidden states — no separate draft model needed\n"
                                    "  • Best on low-entropy tasks (code completion, tests); less gain on open-ended chat"},
    "info_copyspec":         {"zh": "CopySpec — 免模型投机解码\n"
                                    "  • 通过滚动哈希匹配已生成文本的后缀，无需额外草稿模型\n"
                                    "  • 搭配 DFlash 使用可进一步提升重复性内容的生成速度\n"
                                    "  • 用法：在「推测解码」→「推测类型」中选择 copyspec\n"
                                    "  • 适合测试/模板等高度结构化且大量重复的场景",
                              "en": "CopySpec — Model-Free Speculation\n"
                                    "  • Uses rolling-hash suffix matching on generated text — no separate model needed\n"
                                    "  • Pair with DFlash for extra speed on repetitive content\n"
                                    "  • Usage: select 'copyspec' in Speculative → Spec Type\n"
                                    "  • Best for highly structured, repetitive tasks (tests, templates)"},
    "info_fork_note":        {"zh": "⚠ 以上 turbo* 和 dflash/copyspec 参数需要 TurboQuant/DFlash fork 的 llama-server\n"
                                    "  上游 llama.cpp (ggml-org) 尚未合入这些特性。推荐 fork:\n"
                                    "  • BeeLlama.cpp (github.com/Anbeeld/beellama.cpp) — 最完整，含 Windows 预编译包\n"
                                    "  • buun-llama-cpp (github.com/spiritbuun/buun-llama-cpp) — TCQ + DFlash 起源\n"
                                    "  • luce-spec (github.com/luce-spec/llama-cpp-dflash) — 专注 DFlash 服务模式",
                              "en": "⚠ turbo* and dflash/copyspec require a TurboQuant/DFlash-forked llama-server\n"
                                    "  Upstream llama.cpp (ggml-org) has not merged these features yet. Recommended forks:\n"
                                    "  • BeeLlama.cpp (github.com/Anbeeld/beellama.cpp) — most complete, Windows binaries\n"
                                    "  • buun-llama-cpp (github.com/spiritbuun/buun-llama-cpp) — original TCQ + DFlash\n"
                                    "  • luce-spec (github.com/luce-spec/llama-cpp-dflash) — DFlash server mode focus"},
    "info_show":             {"zh": "显示高级特性说明",              "en": "Show Feature Info"},
    "info_hide":             {"zh": "隐藏高级特性说明",              "en": "Hide Feature Info"},
}


def L(key: str, *fmt_args) -> str:
    """Return the string for `key` in the current language, formatted with *fmt_args."""
    entry = STRINGS.get(key, {})
    s = entry.get(_current_lang, key)
    if fmt_args:
        s = s.format(*fmt_args)
    return s


class Locale:
    @staticmethod
    def get() -> str:
        return _current_lang

    @staticmethod
    def toggle():
        global _current_lang
        _current_lang = "en" if _current_lang == "zh" else "zh"
        for cb in _listeners:
            cb()

    @staticmethod
    def listen(callback):
        _listeners.append(callback)

    @staticmethod
    def unlisten(callback):
        if callback in _listeners:
            _listeners.remove(callback)

    @staticmethod
    def current_label() -> str:
        return "中 ⇄ EN" if _current_lang == "zh" else "EN ⇄ 中"
