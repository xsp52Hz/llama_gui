"""
Manages the llama-server subprocess lifecycle: start, health-check, stop, restart.
Bilingual — status messages use locale system.
"""

import os
import subprocess
import sys
import threading
import time
from typing import Callable

from llama_gui.locale import L


class ServerManager:
    def __init__(self, config: dict, on_status: Callable[[str], None]):
        self.config = config
        self._on_status = on_status
        self.process: subprocess.Popen | None = None
        self.ready = threading.Event()
        self._stop_flag = threading.Event()
        self._log_lines: list[str] = []
        self._reader_thread: threading.Thread | None = None

    # ── public API ──────────────────────────────────────────────

    @property
    def is_ready(self) -> bool:
        return self.ready.is_set()

    @property
    def api_url(self) -> str:
        host = self.config.get("server_host", "127.0.0.1")
        port = self.config.get("server_port", 8080)
        # 0.0.0.0 is bind-only — use 127.0.0.1 for local connections
        connect_host = "127.0.0.1" if host == "0.0.0.0" else host
        return f"http://{connect_host}:{port}"

    @property
    def is_router_mode(self) -> bool:
        mp = self.config.get("model_path", "").strip()
        md = self.config.get("models_dir", "").strip()
        # Single-model mode takes priority when model_path is a valid file
        if mp and os.path.isfile(mp):
            return False
        return bool(md and os.path.isdir(md))

    @property
    def log_text(self) -> str:
        return "\n".join(self._log_lines[-200:])

    def start(self) -> bool:
        if self.process is not None:
            return self.ready.is_set()

        self._stop_flag.clear()
        self._log_lines.clear()
        args = self._build_args()

        # Pre-flight checks
        server_bin = str(args[0])
        if not os.path.isfile(server_bin):
            msg = L("err_bin_not_found", server_bin)
            self._on_status(msg)
            self._log_lines.append(L("log_bin_not_found", server_bin))
            return False

        if not self.is_router_mode:
            model_path = self.config.get("model_path", "")
            if not model_path or not os.path.isfile(model_path):
                msg = L("err_model_not_found", model_path)
                self._on_status(msg)
                self._log_lines.append(L("log_model_not_found", model_path))
                return False

        cmd_str = " ".join(str(a) for a in args)
        self._log_lines.append(L("log_cmd", cmd_str))
        self._on_status(L("starting_server"))

        flags = 0
        if sys.platform == "win32":
            flags |= subprocess.CREATE_NEW_PROCESS_GROUP
            flags |= subprocess.CREATE_NO_WINDOW

        # Build env with extra PATH prepended (for GCC runtime DLLs etc.)
        env = os.environ.copy()
        extra_path = self.config.get("extra_path", "").strip()
        if extra_path:
            # Normalize MSYS2/Cygwin-style paths (/c/...) to Windows format (C:/...)
            import re
            normalized = re.sub(r'^/([a-zA-Z])/', r'\1:/', extra_path)
            env["PATH"] = normalized + os.pathsep + env.get("PATH", "")

        try:
            self.process = subprocess.Popen(
                [str(a) for a in args],
                creationflags=flags,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
        except FileNotFoundError:
            self._log_lines.append(L("err_fnf_start"))
            self._on_status(L("err_fnf_status"))
            return False
        except Exception as e:
            self._log_lines.append(L("err_start_failed", e))
            self._on_status(L("err_start_status", e))
            return False

        self._reader_thread = threading.Thread(
            target=self._read_stderr, daemon=True
        )
        self._reader_thread.start()

        ok = self._health_check()
        return ok

    def stop(self):
        self._stop_flag.set()
        if self.process is None:
            return
        self.ready.clear()

        # Phase 1: graceful HTTP shutdown (best-effort)
        self._graceful_shutdown()

        # Phase 2: wait briefly for natural exit
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass

        # Phase 3: force-kill if still alive
        if self.process is not None and self.process.poll() is None:
            if sys.platform == "win32":
                self._kill_tree_windows()
            else:
                self._kill_unix()

        self.process = None
        self._on_status(L("server_stopped_mgr"))

    def _graceful_shutdown(self):
        import urllib.request
        import urllib.error
        try:
            url = f"{self.api_url}/shutdown"
            req = urllib.request.Request(url, method="POST")
            api_key = self.config.get("api_key", "").strip()
            if api_key:
                req.add_header("Authorization", f"Bearer {api_key}")
            urllib.request.urlopen(req, timeout=2)
        except Exception:
            pass

    def _kill_tree_windows(self):
        pid = self.process.pid
        self._log_lines.append(L("server_shutting_down"))

        # Method 1: taskkill /F /T (kills entire process tree)
        try:
            result = subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode == 0:
                try:
                    self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    pass
                if self.process.poll() is not None:
                    return
        except Exception:
            pass

        # Method 2: direct process.kill()
        try:
            self.process.kill()
            self.process.wait(timeout=5)
            if self.process.poll() is not None:
                return
        except Exception:
            pass

        # Method 3: PowerShell Stop-Process (last resort)
        try:
            subprocess.run(
                ["powershell", "-Command", f"Stop-Process -Id {pid} -Force"],
                capture_output=True, text=True, timeout=10,
            )
        except Exception:
            pass

    def _kill_unix(self):
        try:
            self.process.terminate()
        except Exception:
            pass
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                self.process.kill()
                self.process.wait(timeout=3)
            except Exception:
                pass

    def restart(self) -> bool:
        self.stop()
        time.sleep(0.3)
        return self.start()

    # ── internal ────────────────────────────────────────────────

    def _build_args(self) -> list:
        c = self.config

        # Custom command takes full precedence
        custom = c.get("custom_cmd", "").strip()
        if custom:
            import shlex
            try:
                return shlex.split(custom)
            except ValueError:
                pass

        def s(key, default=""):
            return str(c.get(key, default))

        args = [
            c["server_path"],
            "--host", s("server_host", "127.0.0.1"),
            "--port", s("server_port", "8080"),
            "--no-webui",
        ]

        # model_path takes priority → single-model mode (model loaded at startup).
        # Router mode only when model_path is empty and models_dir is set.
        model_path = c.get("model_path", "").strip()
        models_dir = c.get("models_dir", "").strip()
        if model_path and os.path.isfile(model_path):
            args += ["--model", model_path]
        elif models_dir and os.path.isdir(models_dir):
            args += ["--models-dir", models_dir]
            if not c.get("autoload_models", True):
                args.append("--no-models-autoload")
        else:
            args += ["--model", model_path]

        args += [
            "--temp", s("temperature", "0.7"),
            "--top-p", s("top_p", "0.9"),
            "--top-k", s("top_k", "40"),
            "-c", s("context_size", "4096"),
            "-ngl", s("ngl", "0"),
            "-t", s("threads", "4"),
            "--repeat-penalty", s("repeat_penalty", "1.1"),
        ]

        if c.get("seed", -1) >= 0:
            args += ["-s", s("seed")]

        if c.get("use_jinja", True):
            args.append("--jinja")
        else:
            args.append("--no-jinja")

        mmproj = c.get("mmproj_path", "").strip()
        if mmproj and c.get("vision_enabled", False):
            args += ["--mmproj", mmproj]

        if c.get("thinking_enabled", False) and c.get("reasoning_format", "deepseek") != "none":
            args += [
                "--reasoning-format", s("reasoning_format", "deepseek"),
                "--reasoning", s("reasoning_mode", "auto"),
            ]
            budget = c.get("reasoning_budget", -1)
            if budget > 0:
                args += ["--reasoning-budget", s("reasoning_budget")]
        else:
            args += ["--reasoning", "off"]

        tools = c.get("server_tools_enabled", [])
        if c.get("tool_calling_enabled", False) and tools:
            args += ["--tools", ",".join(tools)]
        elif c.get("tool_calling_enabled", False):
            args += ["--tools", "all"]

        bs = c.get("batch_size", 2048)
        if bs != 2048:
            args += ["--batch-size", str(bs)]
        ubs = c.get("ubatch_size", 512)
        if ubs != 512:
            args += ["--ubatch-size", str(ubs)]
        fa = c.get("flash_attn", "auto")
        if fa != "auto":
            args += ["--flash-attn", str(fa)]
        ctk = c.get("cache_type_k", "").strip()
        if ctk:
            args += ["-ctk", ctk]
        ctv = c.get("cache_type_v", "").strip()
        if ctv:
            args += ["-ctv", ctv]
        if c.get("mlock", False):
            args.append("--mlock")
        if c.get("no_mmap", False):
            args.append("--no-mmap")

        dev = c.get("device", "").strip()
        if dev:
            args += ["--device", dev]
        sm = c.get("split_mode", "layer")
        if sm != "layer":
            args += ["--split-mode", sm]
        ts = c.get("tensor_split", "").strip()
        if ts:
            args += ["--tensor-split", ts]
        mg = c.get("main_gpu", 0)
        if mg != 0:
            args += ["--main-gpu", str(mg)]
        if not c.get("kv_offload", True):
            args.append("--no-kv-offload")
        if c.get("cpu_moe", False):
            args.append("--cpu-moe")

        if c.get("embedding", False):
            args.append("--embeddings")
        if c.get("reranking", False):
            args.append("--reranking")
        if c.get("metrics", False):
            args.append("--metrics")
        if c.get("props", False):
            args.append("--props")
        if not c.get("slots_endpoint", True):
            args.append("--no-slots")
        sto = c.get("server_timeout", 600)
        if sto != 600:
            args += ["--timeout", str(sto)]
        thttp = c.get("threads_http", 0)
        if thttp > 0:
            args += ["--threads-http", str(thttp)]
        ps = c.get("parallel_slots", 0)
        if ps > 0:
            args += ["--parallel", str(ps)]
        if not c.get("cont_batching", True):
            args.append("--no-cont-batching")

        if not c.get("cache_prompt", True):
            args.append("--no-cache-prompt")
        cr = c.get("cache_reuse", 0)
        if cr > 0:
            args += ["--cache-reuse", str(cr)]
        cram = c.get("cache_ram", -1)
        if cram >= 0:
            args += ["--cache-ram", str(cram)]
        if not c.get("context_shift", True):
            args.append("--no-context-shift")
        if c.get("no_cache_idle_slots", False):
            args.append("--no-cache-idle-slots")

        for key, flag in [("model_url", "--model-url"), ("hf_repo", "--hf-repo"),
                           ("hf_file", "--hf-file"), ("hf_token", "--hf-token"),
                           ("model_alias", "--alias"), ("lora", "--lora")]:
            val = c.get(key, "").strip()
            if val:
                args += [flag, val]

        spec_type = c.get("spec_type", "none")
        if spec_type and spec_type != "none":
            args += [
                "--spec-type", spec_type,
                "--spec-draft-n-max", s("spec_draft_n_max", "2"),
            ]
        snmin = c.get("spec_draft_n_min", 1)
        if snmin != 1 and spec_type and spec_type != "none":
            args += ["--spec-draft-n-min", str(snmin)]
        draft_model = c.get("model_draft", "").strip()
        if draft_model:
            args += ["--model-draft", draft_model]
            dngl = c.get("spec_draft_ngl", -1)
            if dngl >= 0:
                args += ["--spec-draft-ngl", str(dngl)]
        dpmin = c.get("spec_draft_p_min", 0.0)
        if dpmin != 0.0 and spec_type != "none":
            args += ["--spec-draft-p-min", str(dpmin)]

        api_key = c.get("api_key", "").strip()
        if api_key:
            args += ["--api-key", api_key]

        return args

    def _health_check(self) -> bool:
        import urllib.request
        import urllib.error

        timeout = 30
        start = time.time()
        url = f"{self.api_url}/health"

        while time.time() - start < timeout:
            if self._stop_flag.is_set():
                return False
            if self.process and self.process.poll() is not None:
                self._on_status(L("server_exited", self.process.returncode))
                return False
            try:
                req = urllib.request.Request(url)
                api_key = self.config.get("api_key", "").strip()
                if api_key:
                    req.add_header("Authorization", f"Bearer {api_key}")
                resp = urllib.request.urlopen(req, timeout=2)
                if resp.status == 200:
                    self.ready.set()
                    self._on_status(L("server_running_mgr", self.api_url))
                    return True
            except Exception:
                pass
            time.sleep(0.25)

        self._on_status(L("server_timeout"))
        self.stop()
        return False

    def _read_stderr(self):
        try:
            for line in iter(self.process.stdout.readline, ""):
                if self._stop_flag.is_set():
                    break
                if line:
                    self._log_lines.append(line.rstrip())
        except Exception:
            pass


def scan_gguf_files(base_dir: str, pattern: str = "", max_depth: int = 4) -> list[str]:
    """Scan base_dir recursively for GGUF files, optionally matching pattern.

    Returns absolute file paths, sorted alphabetically.
    pattern can be a substring to filter filenames (e.g. 'mmproj').
    """
    results: list[str] = []
    if not base_dir or not os.path.isdir(base_dir):
        return results
    for root, dirs, files in os.walk(base_dir):
        rel = os.path.relpath(root, base_dir)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        if depth >= max_depth:
            dirs[:] = []
        for f in files:
            if f.endswith(".gguf"):
                if not pattern or pattern.lower() in f.lower():
                    results.append(os.path.join(root, f))
    results.sort()
    return results


def list_available_devices(server_path: str) -> list[str] | None:
    """Run llama-server --list-devices and return parsed device identifiers.

    Returns a list of device strings like ['CUDA0', 'VULKAN0', 'CPU'],
    or None if the command fails.
    """
    if not server_path or not os.path.isfile(server_path):
        return None
    try:
        proc = subprocess.run(
            [server_path, "--list-devices"],
            capture_output=True, text=True, timeout=15,
            creationflags=(subprocess.CREATE_NO_WINDOW
                           if sys.platform == "win32" else 0),
        )
        output = proc.stdout or ""
        if proc.returncode != 0 and not output:
            output = proc.stderr or ""
        if not output.strip():
            return None

        devices: list[str] = []
        for line in output.splitlines():
            line = line.strip()
            if not line:
                continue
            colon_pos = line.find(":")
            if colon_pos > 0:
                name = line[:colon_pos].strip()
                if name and not name.startswith("Available") and not name.startswith("--"):
                    devices.append(name)
        return devices if devices else None
    except Exception:
        return None
