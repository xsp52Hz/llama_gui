"""
Main LlamaGUI application: server lifecycle + chat UI + OpenAI-compatible API.
Bilingual Chinese/English with one-click toggle.
"""

import atexit
import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox
import threading

from llama_gui.config import load_config, save_config
from llama_gui.server_manager import ServerManager, scan_gguf_files
from llama_gui.api_client import ChatAPIClient
from llama_gui.ui_chat import ChatTab
from llama_gui.ui_params import ParamsTab
from llama_gui.ui_log import ServerLogTab
from llama_gui.locale import L, Locale


class LlamaGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(L("window_title"))
        self.root.geometry("1024x768")
        self.root.minsize(900, 650)

        self.config = load_config()
        self.server: ServerManager | None = None
        self.api: ChatAPIClient | None = None
        self._messages: list[dict] = []
        self._generating = False
        self._current_content = ""
        self._current_reasoning = ""
        self._current_tool_calls: list[dict] = []
        self._model_mgmt_visible = False
        self._available_models: list[str] = []
        self._loaded_models: list[str] = []
        self._model_op_pending = False
        self._l10n: list = []

        self._build_ui()
        self._update_api_client()
        Locale.listen(self._apply_locale)

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Safety net: force-kill server on exit even if _on_close is skipped
        atexit.register(self._force_kill_server)

    def _reg(self, widget, key):
        self._l10n.append((lambda t, w=widget: w.config(text=t), key))

    def _apply_locale(self):
        self.root.title(L("window_title"))
        for setter, key in self._l10n:
            setter(L(key))
        # Update server status bar
        if self.server and self.server.is_ready:
            self._server_status_var.set(L("server_running", self.server.api_url))
        elif self.server:
            self._server_status_var.set(L("server_starting"))
        else:
            self._server_status_var.set(L("server_stopped"))

    # ── UI Construction ─────────────────────────────────────────

    def _build_ui(self):
        # Top bar
        top = ttk.Frame(self.root, padding=5)
        top.pack(fill=tk.X)

        # Server status + quick controls
        self._server_status_var = tk.StringVar(value=L("server_stopped"))
        self._server_status_lbl = ttk.Label(top, textvariable=self._server_status_var,
                                            foreground="#cc0000")
        self._server_status_lbl.pack(side=tk.LEFT, padx=(0, 8))

        self._start_btn = ttk.Button(top, text=L("start_server"),
                               command=self._start_server, width=12)
        self._start_btn.pack(side=tk.LEFT, padx=2)
        self._reg(self._start_btn, "start_server")

        self._stop_btn = ttk.Button(top, text=L("stop_server"),
                                     command=self._stop_server, width=12,
                                     state=tk.DISABLED)
        self._stop_btn.pack(side=tk.LEFT, padx=2)
        self._reg(self._stop_btn, "stop_server")

        # Spacer
        ttk.Label(top, text="  ").pack(side=tk.LEFT)

        # ── Model management (router mode, hidden by default) ──
        self._model_mgmt_sep = ttk.Separator(top, orient=tk.VERTICAL)

        self._model_mgmt_frame = ttk.Frame(top)

        self._model_status_var = tk.StringVar(value="")
        self._model_status_lbl = ttk.Label(self._model_mgmt_frame,
            textvariable=self._model_status_var, foreground="#666666")
        self._model_status_lbl.pack(side=tk.LEFT, padx=2)

        self._model_selector_var = tk.StringVar()
        self._model_selector = ttk.Combobox(self._model_mgmt_frame,
            textvariable=self._model_selector_var, state="readonly", width=42)
        self._model_selector.pack(side=tk.LEFT, padx=2)

        self._load_model_btn = ttk.Button(self._model_mgmt_frame,
            text=L("load_model_btn"), command=self._load_model, width=10)
        self._load_model_btn.pack(side=tk.LEFT, padx=1)
        self._reg(self._load_model_btn, "load_model_btn")

        self._unload_model_btn = ttk.Button(self._model_mgmt_frame,
            text=L("unload_model_btn"), command=self._unload_model, width=10)
        self._unload_model_btn.pack(side=tk.LEFT, padx=1)
        self._reg(self._unload_model_btn, "unload_model_btn")

        self._refresh_models_btn = ttk.Button(self._model_mgmt_frame,
            text=L("refresh_models_btn"), command=self._refresh_models, width=8)
        self._refresh_models_btn.pack(side=tk.LEFT, padx=1)
        self._reg(self._refresh_models_btn, "refresh_models_btn")

        model_lbl = ttk.Label(top, text=L("model_label"))
        model_lbl.pack(side=tk.LEFT)
        self._reg(model_lbl, "model_label")
        self._model_var = tk.StringVar(value=self.config.get("model_path", ""))
        self._model_combo = ttk.Combobox(top, textvariable=self._model_var,
            state="readonly", width=45)
        self._model_combo.pack(side=tk.LEFT, padx=2)

        port_lbl = ttk.Label(top, text=L("port_label"))
        port_lbl.pack(side=tk.LEFT, padx=(8, 0))
        self._reg(port_lbl, "port_label")
        self._port_var = tk.IntVar(value=self.config.get("server_port", 8080))
        ttk.Spinbox(top, textvariable=self._port_var, from_=1024, to=65535,
                    width=6).pack(side=tk.LEFT, padx=2)

        # Language toggle
        lang_btn = ttk.Button(top, text=Locale.current_label(),
                              command=Locale.toggle, width=8)
        lang_btn.pack(side=tk.RIGHT, padx=(8, 0))
        self._lang_btn = lang_btn
        # Update the lang button text when locale changes
        Locale.listen(lambda: self._lang_btn.config(text=Locale.current_label()))

        # Notebook
        nb = ttk.Notebook(self.root)
        nb.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))

        self.chat_tab = ChatTab(
            nb, self.config,
            on_send=self._send_message,
            on_stop=self._stop_generation,
            on_clear=self._clear_chat,
            on_submit_tool_result=self._submit_tool_result,
        )
        nb.add(self.chat_tab, text=L("tab_chat"))

        self.params_tab = ParamsTab(
            nb, self.config,
            on_save=self._save_config,
            on_restart=self._restart_server,
            on_model_path_change=self._sync_top_model_display,
            on_load_model=self._params_load_model,
            on_unload_model=self._params_unload_model,
        )
        nb.add(self.params_tab, text=L("tab_params"))

        self.log_tab = ServerLogTab(nb)
        nb.add(self.log_tab, text=L("tab_log"))

        # Track notebook tab labels
        self._nb = nb
        Locale.listen(self._apply_tab_labels)

        # Hide model management initially (shown in router mode only)
        self._hide_model_management()

        # Auto-populate model combobox from models_dir
        self._scan_model_files(silent=True)

    def _apply_tab_labels(self):
        self._nb.tab(0, text=L("tab_chat"))
        self._nb.tab(1, text=L("tab_params"))
        self._nb.tab(2, text=L("tab_log"))

    # ── Server lifecycle ────────────────────────────────────────

    def _start_server(self):
        self.config["server_port"] = self._port_var.get()

        if not self.config.get("server_path"):
            messagebox.showerror(L("config_title"), L("err_no_server_path"))
            return

        # Only require model_path when not in router mode
        mp = self.config.get("model_path", "")
        md = self.config.get("models_dir", "").strip()
        is_router = (not mp or not os.path.isfile(mp)) and md and os.path.isdir(md)
        if not is_router and not (mp and os.path.isfile(mp)):
            messagebox.showerror(L("config_title"), L("err_no_model_path"))
            return

        self.server = ServerManager(self.config, self._on_server_status)
        self._start_btn.config(state=tk.DISABLED)
        self._server_status_var.set(L("server_starting"))
        self._server_status_lbl.configure(foreground="#cc8800")

        def _do_start():
            ok = self.server.start()
            self.root.after(0, lambda: self._on_server_ready(ok))

        threading.Thread(target=_do_start, daemon=True).start()

    def _on_server_ready(self, ok: bool):
        if ok:
            self._server_status_var.set(L("server_running", self.server.api_url))
            self._server_status_lbl.configure(foreground="#006600")
            self._start_btn.config(state=tk.DISABLED)
            self._stop_btn.config(state=tk.NORMAL)
            self._update_api_client()
            self.chat_tab.update_status(L("connected_status", self.server.api_url))
            self.log_tab.set_server(self.server)
            if self.server.is_router_mode:
                self._show_model_management()
                self.root.after(500, self._refresh_models)
            else:
                self._hide_model_management()
        else:
            self._server_status_var.set(L("server_failed"))
            self._start_btn.config(state=tk.NORMAL)
            self._stop_btn.config(state=tk.DISABLED)
            log = self.server.log_text if self.server else ""
            if log:
                messagebox.showerror(L("config_title"),
                    f"{L('err_server_start')}{log[-2000:]}")

    def _stop_server(self, on_done=None):
        server = self.server
        self.server = None

        if server:
            self._stop_generation()
        self._hide_model_management()
        self._loaded_models.clear()
        self._available_models.clear()
        self._model_op_pending = False
        self.log_tab.clear_server()

        self._start_btn.config(state=tk.DISABLED)
        self._stop_btn.config(state=tk.DISABLED)
        self._server_status_var.set(L("server_stopping"))
        self._server_status_lbl.configure(foreground="#cc8800")
        self.chat_tab.update_status(L("server_stopping"))

        if server is None:
            self._on_server_stopped(on_done)
            return

        def _do_stop():
            server.stop()
            self.root.after(0, lambda: self._on_server_stopped(on_done))

        threading.Thread(target=_do_stop, daemon=True).start()

    def _on_server_stopped(self, on_done=None):
        self._server_status_var.set(L("server_stopped"))
        self._server_status_lbl.configure(foreground="#cc0000")
        self._start_btn.config(state=tk.NORMAL)
        self._stop_btn.config(state=tk.DISABLED)
        self.chat_tab.update_status(L("server_stopped_status"))
        if on_done:
            on_done()

    def _restart_server(self):
        self._save_config()
        self._stop_server(on_done=self._start_server)

    def _on_server_status(self, text: str):
        self.root.after(0, lambda: self.chat_tab.update_status(text))

    def _update_api_client(self):
        if self.server and self.server.is_ready:
            self.api = ChatAPIClient(
                self.server.api_url,
                api_key=self.config.get("api_key", ""),
            )
        else:
            host = self.config.get("server_host", "127.0.0.1")
            port = self.config.get("server_port", 8080)
            connect_host = "127.0.0.1" if host == "0.0.0.0" else host
            self.api = ChatAPIClient(
                f"http://{connect_host}:{port}",
                api_key=self.config.get("api_key", ""),
            )

    def _scan_model_files(self, silent: bool = False):
        """Populate the model_path combobox with GGUF files from models_dir."""
        md = self.config.get("models_dir", "").strip()
        if not md or not os.path.isdir(md):
            cur = self._model_var.get().strip()
            if cur:
                md = os.path.dirname(cur)
        files = scan_gguf_files(md) if md else []
        if files:
            self._model_combo["values"] = files
            self._model_combo["height"] = min(16, len(files))
        elif md and not silent:
            messagebox.showinfo(L("scan_devices_title"), L("no_models_available"))

    # ── Model management (router mode) ───────────────────────────

    def _show_model_management(self):
        if self._model_mgmt_visible:
            return
        self._model_mgmt_sep.pack(side=tk.LEFT, fill=tk.Y, padx=5)
        self._model_mgmt_frame.pack(side=tk.LEFT, padx=2)
        self._model_mgmt_visible = True

    def _hide_model_management(self):
        if not self._model_mgmt_visible:
            return
        self._model_mgmt_sep.pack_forget()
        self._model_mgmt_frame.pack_forget()
        self._model_mgmt_visible = False

    def _set_model_controls_state(self, state: str):
        self._model_selector.config(state=state)
        self._load_model_btn.config(state=state)
        self._unload_model_btn.config(state=state)
        self._refresh_models_btn.config(state=state)

    def _load_model(self):
        if not self.server or not self.server.is_ready or self._model_op_pending:
            return
        model_name = self._model_selector_var.get().strip()
        if not model_name:
            messagebox.showwarning(L("config_title"), L("err_no_model_selected"))
            return
        if model_name in self._loaded_models:
            messagebox.showinfo(L("config_title"), L("model_loaded", model_name))
            return

        self._model_op_pending = True
        self._set_model_controls_state(tk.DISABLED)
        self._model_status_var.set(L("loading_model", model_name))
        self._model_status_lbl.configure(foreground="#cc8800")

        def _do_load():
            result = self.api.load_model(model_name)
            self.root.after(0, lambda: self._on_model_loaded(model_name, result))

        threading.Thread(target=_do_load, daemon=True).start()

    def _on_model_loaded(self, model_name: str, result: dict | None):
        self._model_op_pending = False
        self._set_model_controls_state(tk.NORMAL)
        if result is not None:
            self._loaded_models.append(model_name)
            self._model_status_var.set(L("model_loaded", model_name))
            self._model_status_lbl.configure(foreground="#006600")
            self._refresh_models()
        else:
            self._model_status_var.set(L("model_load_failed", model_name))
            self._model_status_lbl.configure(foreground="#cc0000")

    def _unload_model(self):
        if not self.server or not self.server.is_ready or self._model_op_pending:
            return
        model_name = self._model_selector_var.get().strip()
        if not model_name:
            messagebox.showwarning(L("config_title"), L("err_no_model_selected"))
            return
        if model_name not in self._loaded_models:
            messagebox.showinfo(L("config_title"), L("no_model_loaded"))
            return

        self._model_op_pending = True
        self._set_model_controls_state(tk.DISABLED)
        self._model_status_var.set(L("unloading_model", model_name))
        self._model_status_lbl.configure(foreground="#cc8800")

        def _do_unload():
            result = self.api.unload_model(model_name)
            self.root.after(0, lambda: self._on_model_unloaded(model_name, result))

        threading.Thread(target=_do_unload, daemon=True).start()

    def _on_model_unloaded(self, model_name: str, result: dict | None):
        self._model_op_pending = False
        self._set_model_controls_state(tk.NORMAL)
        if result is not None:
            if model_name in self._loaded_models:
                self._loaded_models.remove(model_name)
            self._model_status_var.set(L("model_unloaded", model_name))
            self._model_status_lbl.configure(foreground="#006600")
            self._refresh_models()
        else:
            self._model_status_var.set(L("model_unload_failed", model_name))
            self._model_status_lbl.configure(foreground="#cc0000")

    def _refresh_models(self):
        if not self.server or not self.server.is_ready:
            return

        def _do_refresh():
            try:
                result = self.api.list_models()
            except Exception:
                result = None
            self.root.after(0, lambda: self._on_models_listed(result))

        threading.Thread(target=_do_refresh, daemon=True).start()

    def _on_models_listed(self, result: dict | None):
        models: list[str] = []
        loaded: list[str] = []

        # Always scan directory for available GGUF files
        md = self.config.get("models_dir", "").strip()
        if md and os.path.isdir(md):
            seen = set()
            for root, dirs, files in os.walk(md):
                rel = os.path.relpath(root, md)
                depth = 0 if rel == "." else rel.count(os.sep) + 1
                if depth >= 4:
                    dirs[:] = []
                for f in files:
                    if f.endswith(".gguf"):
                        # Use path relative to models_dir so same-named files
                        # in different subdirs are distinct
                        if rel == ".":
                            name = f
                        else:
                            name = rel.replace("\\", "/") + "/" + f
                        if name not in seen:
                            seen.add(name)
                            models.append(name)
            models.sort()

        # Use API to mark which models are currently loaded
        if result and "data" in result:
            for m in result["data"]:
                mid = m.get("id", "")
                status = m.get("status", "").lower()
                if (status == "loaded" or m.get("loaded", False)) and mid:
                    # API may return just filename; match against scanned names
                    matched = mid
                    if mid not in models:
                        for name in models:
                            if name == mid or name.endswith("/" + mid):
                                matched = name
                                break
                    if matched not in loaded:
                        loaded.append(matched)

        self._available_models = models
        self._loaded_models = loaded
        self._model_selector["values"] = models

        if loaded:
            self._model_status_var.set(L("model_loaded", ", ".join(loaded)))
            self._model_status_lbl.configure(foreground="#006600")
        elif models:
            self._model_status_var.set(L("no_model_loaded"))
            self._model_status_lbl.configure(foreground="#666666")
        else:
            self._model_status_var.set(L("no_models_available"))
            self._model_status_lbl.configure(foreground="#cc0000")

    def _params_load_model(self, model_path: str):
        """Set the active model file (before server starts)."""
        if not model_path:
            messagebox.showwarning(L("config_title"), L("err_no_model_selected"))
            return
        if not os.path.isfile(model_path):
            messagebox.showwarning(L("config_title"), L("err_model_not_found", model_path))
            return
        self.config["model_path"] = model_path
        self._model_var.set(model_path)
        name = os.path.basename(model_path)
        messagebox.showinfo(L("config_title"), L("model_loaded", name))

    def _params_unload_model(self, model_path: str):
        """Clear the active model file."""
        self.config["model_path"] = ""
        self._model_var.set("")
        messagebox.showinfo(L("config_title"), L("model_unloaded", os.path.basename(model_path) if model_path else ""))

    # ── Chat ────────────────────────────────────────────────────

    def _send_message(self):
        if self._generating:
            return
        if not self.server or not self.server.is_ready:
            messagebox.showwarning(L("config_title"), L("not_ready_warn"))
            return

        # Dismiss pending tool result input
        self.chat_tab.hide_tool_result_input()
        self._current_tool_calls = []

        user_text = self.chat_tab.get_user_input()
        images = self.chat_tab.image_paths
        system = self.chat_tab.system_prompt
        tools = self.chat_tab.tools

        if not user_text and not images:
            return

        # Warn if images sent but vision not enabled
        if images and not self.config.get("vision_enabled", False):
            if not messagebox.askyesno(L("vision_warn_title"),
                                        L("vision_warn_msg") + "\n\n" + L("vision_send_anyway")):
                return

        # Display user message
        self.chat_tab.chat_display.append_user_message(user_text)
        for img in images:
            name = img.split("/")[-1].split("\\")[-1]
            self.chat_tab.chat_display.append_image_placeholder(name)

        self.chat_tab.clear_input()

        # Add user message to history
        user_content: list[dict] = []
        if images:
            for path in images:
                uri = ChatAPIClient.encode_image_to_data_uri(path)
                user_content.append({
                    "type": "image_url",
                    "image_url": {"url": uri},
                })
        user_content.append({"type": "text", "text": user_text})
        user_msg = {"role": "user", "content": user_content if len(user_content) > 1 else user_text}
        self._messages.append(user_msg)

        # Build full messages array (system + history)
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.extend(self._messages)

        self._generating = True
        self.chat_tab.set_sending(True)
        self._current_content = ""
        self._current_reasoning = ""
        self._current_tool_calls = []

        reasoning_fmt = self.config.get("reasoning_format") if self.config.get(
            "thinking_enabled") else None
        enable_thinking = self.config.get("thinking_enabled", False) or None

        if tools:
            pass
        elif self.config.get("tool_calling_enabled"):
            tools = None

        def _do_request():
            self.api.chat_completion(
                messages=messages,
                stream=True,
                temperature=self.config.get("temperature", 0.7),
                top_p=self.config.get("top_p", 0.9),
                top_k=self.config.get("top_k", 40),
                max_tokens=self.config.get("max_tokens", 512),
                repeat_penalty=self.config.get("repeat_penalty", 1.1),
                seed=self.config.get("seed", -1),
                tools=tools if tools else None,
                enable_thinking=enable_thinking,
                reasoning_format=reasoning_fmt,
                on_delta=lambda d: self.root.after(0, lambda: self._on_delta(d)),
                on_done=lambda d: self.root.after(0, lambda: self._on_done(d)),
                on_error=lambda e: self.root.after(0, lambda: self._on_error(e)),
            )

        threading.Thread(target=_do_request, daemon=True).start()

    def _on_delta(self, delta: dict):
        content = delta.get("content")
        reasoning = delta.get("reasoning_content")
        tool_calls = delta.get("tool_calls")

        if reasoning:
            self._current_reasoning += reasoning
            self.chat_tab.chat_display.append_thinking_delta(reasoning)
        if content:
            self._current_content += content
            self.chat_tab.chat_display.append_content_delta(content)
        if tool_calls:
            for tc in tool_calls:
                func = tc.get("function", {})
                name = func.get("name")
                args = func.get("arguments", "")
                idx = tc.get("index", 0)
                if name:
                    tc_id = tc.get("id", "")
                    self.chat_tab.chat_display.start_tool_call(name, tc_id)
                if args:
                    self.chat_tab.chat_display.append_tool_args_delta(args)
                if name and idx is not None:
                    if idx >= len(self._current_tool_calls):
                        self._current_tool_calls.append({
                            "id": tc.get("id", f"call_{idx}"),
                            "type": "function",
                            "function": {"name": name, "arguments": ""}
                        })
                    self._current_tool_calls[idx]["function"]["name"] = name
                if args and idx is not None and idx < len(self._current_tool_calls):
                    self._current_tool_calls[idx]["function"]["arguments"] += args

    def _on_done(self, result: dict):
        self.chat_tab.chat_display.end_thinking()
        self.chat_tab.chat_display.end_tool_call()

        asst_msg: dict = {"role": "assistant", "content": self._current_content}
        if self._current_reasoning:
            asst_msg["reasoning_content"] = self._current_reasoning
        if self._current_tool_calls:
            asst_msg["content"] = None
            asst_msg["tool_calls"] = self._current_tool_calls
        self._messages.append(asst_msg)

        if self._current_tool_calls and self.chat_tab.tools:
            self._generating = False
            self.chat_tab.set_sending(False)
            self.chat_tab.show_tool_result_input(self._current_tool_calls)
            return

        self._generating = False
        self.chat_tab.set_sending(False)

    def _on_error(self, msg: str):
        if "mmproj" in msg.lower() or "image input is not supported" in msg.lower():
            self.chat_tab.chat_display.append_error(msg + L("mmproj_hint"))
        else:
            self.chat_tab.chat_display.append_error(msg)
        self._generating = False
        self.chat_tab.set_sending(False)

    def _submit_tool_result(self):
        result_text = self.chat_tab.get_tool_result()
        if not result_text:
            return

        self.chat_tab.hide_tool_result_input()

        for tc in self._current_tool_calls:
            self._messages.append({
                "role": "tool",
                "tool_call_id": tc.get("id", ""),
                "content": result_text,
            })

        self._current_tool_calls = []
        self._current_content = ""
        self._current_reasoning = ""

        self._generating = True
        self.chat_tab.set_sending(True)

        messages = []
        system = self.chat_tab.system_prompt
        if system:
            messages.append({"role": "system", "content": system})
        messages.extend(self._messages)

        reasoning_fmt = self.config.get("reasoning_format") if self.config.get(
            "thinking_enabled") else None
        enable_thinking = self.config.get("thinking_enabled", False) or None

        def _do_request():
            self.api.chat_completion(
                messages=messages,
                stream=True,
                temperature=self.config.get("temperature", 0.7),
                top_p=self.config.get("top_p", 0.9),
                top_k=self.config.get("top_k", 40),
                max_tokens=self.config.get("max_tokens", 512),
                repeat_penalty=self.config.get("repeat_penalty", 1.1),
                seed=self.config.get("seed", -1),
                tools=self.chat_tab.tools if self.chat_tab.tools else None,
                enable_thinking=enable_thinking,
                reasoning_format=reasoning_fmt,
                on_delta=lambda d: self.root.after(0, lambda: self._on_delta(d)),
                on_done=lambda d: self.root.after(0, lambda: self._on_done(d)),
                on_error=lambda e: self.root.after(0, lambda: self._on_error(e)),
            )

        threading.Thread(target=_do_request, daemon=True).start()

    def _stop_generation(self):
        self._generating = False
        self.chat_tab.set_sending(False)

    def _clear_chat(self):
        self._messages.clear()
        self._current_tool_calls.clear()
        self.chat_tab.hide_tool_result_input()
        self.chat_tab.chat_display.clear()

    # ── Config ──────────────────────────────────────────────────

    def _sync_top_model_display(self, path: str = ""):
        """Update the read-only top-bar model display from config or explicit value."""
        val = path or self.config.get("model_path", "")
        self._model_var.set(val)

    def _save_config(self):
        self.config["server_port"] = self._port_var.get()
        save_config(self.config)
        messagebox.showinfo(L("config_title"), L("config_saved"))

    def _on_close(self):
        self._save_config()
        self._stop_generation()
        if self.server:
            self.server.stop()
            self.server = None
        self.root.destroy()

    def _force_kill_server(self):
        """atexit safety net — kill server even if _on_close was skipped."""
        if self.server is None or self.server.process is None:
            return
        pid = self.server.process.pid
        if pid is None:
            return
        try:
            import subprocess as sp
            sp.run(["taskkill", "/F", "/T", "/PID", str(pid)],
                   capture_output=True, timeout=10)
        except Exception:
            try:
                sp.run(["powershell", "-Command",
                        f"Stop-Process -Id {pid} -Force"],
                       capture_output=True, timeout=10)
            except Exception:
                pass


# ── Entry point ─────────────────────────────────────────────────

def main():
    root = tk.Tk()

    try:
        style = ttk.Style()
        available = style.theme_names()
        for preferred in ("vista", "clam", "alt"):
            if preferred in available:
                style.theme_use(preferred)
                break
    except Exception:
        pass

    app = LlamaGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
