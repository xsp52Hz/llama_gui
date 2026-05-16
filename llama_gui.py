#!/usr/bin/env python3
"""
Launch the llama.cpp GUI with OpenAI-compatible API, vision, thinking, and tool calling.

Standalone usage:
  python llama_gui.py
  python llama_gui.py --server-path ./llama-server --model-path ./model.gguf --port 8080

Dependencies: pip install requests
"""

import argparse
import os
import sys

from llama_gui.app import main
from llama_gui.config import load_config, save_config, CONFIG_FILE


def _parse_args():
    p = argparse.ArgumentParser(
        description="llama.cpp GUI with OpenAI-compatible API")
    p.add_argument("--server-path", help="Path to llama-server binary")
    p.add_argument("--model-path", help="Path to GGUF model file")
    p.add_argument("--mmproj-path", help="Path to mmproj (vision projector)")
    p.add_argument("--port", type=int, help="Server port (default: 8080)")
    p.add_argument("--host", default="127.0.0.1",
                   help="Server host (default: 127.0.0.1)")
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()

    # Override config with CLI args
    cfg = load_config()
    changed = False
    for key in ("server_path", "model_path", "mmproj_path"):
        val = getattr(args, key, None)
        if val:
            cfg[key] = os.path.abspath(val)
            changed = True
    if args.port:
        cfg["server_port"] = args.port
        changed = True
    if args.host:
        cfg["server_host"] = args.host
        changed = True
    if changed:
        save_config(cfg)
        print(f"Config saved to {CONFIG_FILE}")

    main()
