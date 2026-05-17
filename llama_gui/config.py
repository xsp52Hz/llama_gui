"""
Configuration persistence for llama_gui.
Loads/saves settings from ~/.llama_gui_config.json.
Migrates old keys (llama_cli_path -> server_path) on load.
"""

import json
import os
import shutil
import sys
from pathlib import Path

CONFIG_FILE = Path.home() / ".llama_gui_config.json"

# Try to auto-detect server binary from PATH, common locations, or repo-relative
def _default_server_path() -> str:
    # 1. Check PATH first (most portable)
    server_name = "llama-server.exe" if sys.platform == "win32" else "llama-server"
    in_path = shutil.which(server_name)
    if in_path:
        return in_path

    # 2. Common build locations relative to this repo
    repo_root = Path(__file__).resolve().parent.parent  # llama_gui/ -> repo root
    candidates = [
        repo_root / "build" / "bin" / "Release" / server_name,
        repo_root / "build" / "bin" / server_name,
    ]
    for c in candidates:
        if c.is_file():
            return str(c)

    # 3. Common installation paths
    if sys.platform == "win32":
        extra = [
            Path.home() / "llama.cpp" / "build" / "bin" / "Release" / server_name,
            Path("C:/") / "llama.cpp" / "build" / "bin" / "Release" / server_name,
        ]
        for c in extra:
            if c.is_file():
                return str(c)

    return ""


DEFAULTS = {
    # --- paths ---
    "server_path": _default_server_path(),
    "model_path": "",
    "mmproj_path": "",

    # --- server network ---
    "server_host": "127.0.0.1",
    "server_port": 8080,
    "api_key": "",

    # --- capabilities ---
    "vision_enabled": False,
    "thinking_enabled": False,
    "tool_calling_enabled": False,
    "use_jinja": True,

    # --- reasoning ---
    "reasoning_format": "deepseek",
    "reasoning_budget": -1,
    "reasoning_mode": "auto",

    # --- sampling ---
    "temperature": 0.7,
    "top_p": 0.9,
    "top_k": 40,
    "max_tokens": 512,
    "context_size": 4096,
    "ngl": 0,
    "threads": os.cpu_count() or 4,
    "repeat_penalty": 1.1,
    "seed": -1,

    # --- performance ---
    "batch_size": 2048,
    "ubatch_size": 512,
    "flash_attn": "auto",
    "cache_type_k": "",
    "cache_type_v": "",
    "mlock": False,
    "no_mmap": False,

    # --- GPU ---
    "device": "",
    "split_mode": "layer",
    "tensor_split": "",
    "main_gpu": 0,
    "kv_offload": True,
    "cpu_moe": False,

    # --- server features ---
    "embedding": False,
    "reranking": False,
    "metrics": False,
    "props": False,
    "slots_endpoint": True,
    "server_timeout": 600,
    "threads_http": 0,
    "parallel_slots": 0,
    "cont_batching": True,

    # --- cache & context ---
    "cache_prompt": True,
    "cache_reuse": 0,
    "cache_ram": -1,
    "context_shift": True,
    "no_cache_idle_slots": False,

    # --- router mode ---
    "models_dir": "",
    "autoload_models": True,

    # --- model loading ---
    "model_url": "",
    "hf_repo": "",
    "hf_file": "",
    "hf_token": "",
    "model_alias": "",
    "lora": "",

    # --- speculative ---
    "spec_type": "none",
    "spec_draft_n_max": 2,
    "spec_draft_n_min": 1,
    "model_draft": "",
    "spec_draft_ngl": -1,
    "spec_draft_p_min": 0.0,

    # --- tools ---
    "server_tools_enabled": [],
    "system_prompt": "",

    # --- advanced ---
    "custom_cmd": "",
    "extra_path": "",
}

# Keys that existed in the old config that map to new names
_MIGRATIONS = {
    "llama_cli_path": "server_path",
}


def load_config() -> dict:
    cfg = dict(DEFAULTS)
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
        except Exception:
            saved = {}

        # Migrate old llama_cli_path -> server_path
        if "llama_cli_path" in saved and "server_path" not in saved:
            old_path = saved.pop("llama_cli_path")
            if old_path:
                old_dir = os.path.dirname(old_path)
                server_path = os.path.join(old_dir, "llama-server.exe")
                if os.path.isfile(server_path):
                    saved["server_path"] = server_path
                else:
                    saved["server_path"] = ""

        for old_key in _MIGRATIONS:
            saved.pop(old_key, None)

        cfg.update(saved)

    # Fix server_path: replace llama-cli.exe with llama-server.exe
    sp = cfg.get("server_path", "")
    if sp and ("llama-cli" in os.path.basename(sp)):
        server_dir = os.path.dirname(sp)
        new_sp = os.path.join(server_dir, "llama-server.exe")
        if os.path.isfile(new_sp):
            cfg["server_path"] = new_sp
        else:
            auto = _default_server_path()
            if auto:
                cfg["server_path"] = auto

    if not cfg.get("server_path"):
        cfg["server_path"] = _default_server_path()
    return cfg


def save_config(cfg: dict) -> None:
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
