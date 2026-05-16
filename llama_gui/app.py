"""
Main LlamaGUI application: server lifecycle + chat UI + OpenAI-compatible API.
Bilingual Chinese/English with one-click toggle.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading

from llama_gui.config import load_config, save_config
from llama_gui.server_manager import ServerManager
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
        self._l10n: list = []

        self._build_ui()
        self._update_api_client()
        Locale.listen(self._apply_locale)

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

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

        model_lbl = ttk.Label(top, text=L("model_label"))
        model_lbl.pack(side=tk.LEFT)
        self._reg(model_lbl, "model_label")
        self._model_var = tk.StringVar(value=self.config.get("model_path", ""))
        ttk.Entry(top, textvariable=self._model_var, width=36).pack(
            side=tk.LEFT, padx=2)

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
        )
        nb.add(self.params_tab, text=L("tab_params"))

        self.log_tab = ServerLogTab(nb)
        nb.add(self.log_tab, text=L("tab_log"))

        # Track notebook tab labels
        self._nb = nb
        Locale.listen(self._apply_tab_labels)

    def _apply_tab_labels(self):
        self._nb.tab(0, text=L("tab_chat"))
        self._nb.tab(1, text=L("tab_params"))
        self._nb.tab(2, text=L("tab_log"))

    # ── Server lifecycle ────────────────────────────────────────

    def _start_server(self):
        self.config["model_path"] = self._model_var.get()
        self.config["server_port"] = self._port_var.get()

        if not self.config.get("server_path"):
            messagebox.showerror(L("config_title"), L("err_no_server_path"))
            return
        if not self.config.get("model_path"):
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
        else:
            self._server_status_var.set(L("server_failed"))
            self._start_btn.config(state=tk.NORMAL)
            self._stop_btn.config(state=tk.DISABLED)
            log = self.server.log_text if self.server else ""
            if log:
                messagebox.showerror(L("config_title"),
                    f"{L('err_server_start')}{log[-2000:]}")

    def _stop_server(self):
        if self.server:
            self._stop_generation()
            self.server.stop()
            self.server = None
        self.log_tab.clear_server()
        self._server_status_var.set(L("server_stopped"))
        self._server_status_lbl.configure(foreground="#cc0000")
        self._start_btn.config(state=tk.NORMAL)
        self._stop_btn.config(state=tk.DISABLED)
        self.chat_tab.update_status(L("server_stopped_status"))

    def _restart_server(self):
        self._save_config()
        self._stop_server()
        self._start_server()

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
            self.api = ChatAPIClient(
                f"http://{host}:{port}",
                api_key=self.config.get("api_key", ""),
            )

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

    def _save_config(self):
        self.config["model_path"] = self._model_var.get()
        self.config["server_port"] = self._port_var.get()
        save_config(self.config)
        messagebox.showinfo(L("config_title"), L("config_saved"))

    def _on_close(self):
        self._save_config()
        self._stop_server()
        self.root.destroy()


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
