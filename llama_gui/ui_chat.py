"""
Chat tab: system prompt, image upload, tool editor, chat display, input area.
Bilingual — labels update on language toggle.
"""

import json
import tkinter as tk
from tkinter import ttk, filedialog
from typing import Callable

from llama_gui.chat_display import ChatDisplay
from llama_gui.locale import L, Locale


class ChatTab(ttk.Frame):
    def __init__(self, parent, config: dict,
                 on_send: Callable, on_stop: Callable, on_clear: Callable,
                 on_submit_tool_result: Callable | None = None):
        super().__init__(parent, padding=5)
        self.config = config
        self._on_send = on_send
        self._on_stop = on_stop
        self._on_clear_cb = on_clear
        self._on_submit_tool_result = on_submit_tool_result
        self._image_paths: list[str] = []
        self._tools: list[dict] = []
        self._tool_result_shown = False
        self._l10n: list = []
        self._build()
        Locale.listen(self._apply_locale)

    def _reg(self, widget, key):
        self._l10n.append((lambda t, w=widget: w.config(text=t), key))

    def _apply_locale(self):
        for setter, key in self._l10n:
            setter(L(key))

    # ── public properties ───────────────────────────────────────

    @property
    def system_prompt(self) -> str:
        return self._sys_var.get().strip()

    @property
    def image_paths(self) -> list[str]:
        return list(self._image_paths)

    @property
    def tools(self) -> list[dict]:
        return list(self._tools)

    def get_user_input(self) -> str:
        return self._input_text.get("1.0", tk.END).strip()

    def clear_input(self):
        self._input_text.delete("1.0", tk.END)

    def set_sending(self, sending: bool):
        if sending:
            self._send_btn.config(state=tk.DISABLED)
            self._stop_btn.config(state=tk.NORMAL)
        else:
            self._send_btn.config(state=tk.NORMAL)
            self._stop_btn.config(state=tk.DISABLED)

    def update_status(self, text: str):
        self._status_var.set(text)

    # ── UI construction ─────────────────────────────────────────

    def _build(self):
        # -- Status bar --
        status_frame = ttk.Frame(self)
        status_frame.pack(fill=tk.X, pady=(0, 4))

        self._status_var = tk.StringVar(value=L("not_started"))
        ttk.Label(status_frame, textvariable=self._status_var,
                  foreground="#666666").pack(side=tk.LEFT)

        copy_btn = ttk.Button(status_frame, text=L("copy_api_url"),
                              command=self._copy_api_url, width=14)
        copy_btn.pack(side=tk.RIGHT)
        self._reg(copy_btn, "copy_api_url")

        # -- System prompt --
        sys_lbl = ttk.Label(self, text=L("system_prompt_label"))
        sys_lbl.pack(anchor=tk.W)
        self._reg(sys_lbl, "system_prompt_label")
        self._sys_var = tk.StringVar(value=self.config.get("system_prompt", ""))
        sys_entry = ttk.Entry(self, textvariable=self._sys_var)
        sys_entry.pack(fill=tk.X, pady=(0, 4))

        # -- Image upload --
        img_frame = ttk.Frame(self)
        img_frame.pack(fill=tk.X, pady=(0, 4))
        attach_btn = ttk.Button(img_frame, text=L("attach_images"),
                                command=self._attach_images, width=12)
        attach_btn.pack(side=tk.LEFT)
        self._reg(attach_btn, "attach_images")
        self._img_label = ttk.Label(img_frame, text="", foreground="#6666aa")
        self._img_label.pack(side=tk.LEFT, padx=8)
        clear_img_btn = ttk.Button(img_frame, text=L("clear_images"),
                                   command=self._clear_images, width=10)
        clear_img_btn.pack(side=tk.LEFT)
        self._reg(clear_img_btn, "clear_images")

        # -- Tool editor --
        self._tool_frame = ttk.LabelFrame(self, text=L("tool_frame_label"), padding=4)
        self._reg(self._tool_frame, "tool_frame_label")
        self._tool_header = ttk.Frame(self._tool_frame)
        self._tool_header.pack(fill=tk.X)
        add_btn = ttk.Button(self._tool_header, text=L("add_tool"),
                             command=self._add_tool_row, width=10)
        add_btn.pack(side=tk.LEFT)
        self._reg(add_btn, "add_tool")
        clear_btn = ttk.Button(self._tool_header, text=L("clear_all_tools"),
                               command=self._clear_tools, width=10)
        clear_btn.pack(side=tk.LEFT, padx=4)
        self._reg(clear_btn, "clear_all_tools")
        self._tool_rows_frame = ttk.Frame(self._tool_frame)
        self._tool_rows_frame.pack(fill=tk.X, pady=(2, 0))
        self._tool_frame.pack(fill=tk.X, pady=(0, 4))

        # -- Chat display --
        self.chat_display = ChatDisplay(self)
        self.chat_display.pack(fill=tk.BOTH, expand=True)

        # -- Tool result input (hidden by default) --
        self._tool_result_frame = ttk.LabelFrame(self, text=L("tool_result_label"), padding=4)
        self._reg(self._tool_result_frame, "tool_result_label")
        self._tool_result_label = ttk.Label(self._tool_result_frame,
                                             text="", foreground="#004499")
        self._tool_result_label.pack(anchor=tk.W, pady=(0, 3))

        self._tool_result_text = tk.Text(self._tool_result_frame, height=4,
                                          wrap=tk.WORD, font=("Consolas", 10))
        self._tool_result_text.pack(fill=tk.X, pady=(0, 3))

        tr_btn_frame = ttk.Frame(self._tool_result_frame)
        tr_btn_frame.pack(fill=tk.X)
        submit_btn = ttk.Button(tr_btn_frame, text=L("submit_continue"),
                                command=self._on_tool_result_submit, width=18)
        submit_btn.pack(side=tk.LEFT, padx=2)
        self._reg(submit_btn, "submit_continue")
        cancel_btn = ttk.Button(tr_btn_frame, text=L("cancel_btn"),
                                command=self._hide_tool_result, width=8)
        cancel_btn.pack(side=tk.LEFT, padx=2)
        self._reg(cancel_btn, "cancel_btn")

        # -- Input area --
        input_frame = ttk.Frame(self)
        input_frame.pack(fill=tk.X, pady=(5, 0))

        self._input_text = tk.Text(input_frame, height=3, wrap=tk.WORD,
                                    font=("Microsoft YaHei UI", 10))
        self._input_text.pack(fill=tk.X, side=tk.LEFT, expand=True)
        self._input_text.bind("<Control-Return>", lambda e: self._on_send())

        btn_frame = ttk.Frame(input_frame)
        btn_frame.pack(side=tk.RIGHT, padx=(4, 0), fill=tk.Y)

        self._send_btn = ttk.Button(btn_frame, text=L("send_btn"),
                                     command=self._on_send, width=16)
        self._send_btn.pack(pady=(0, 2))
        self._reg(self._send_btn, "send_btn")
        self._stop_btn = ttk.Button(btn_frame, text=L("stop_btn"),
                                     command=self._on_stop, width=16, state=tk.DISABLED)
        self._stop_btn.pack()
        self._reg(self._stop_btn, "stop_btn")
        clear_btn2 = ttk.Button(btn_frame, text=L("clear_chat_btn"),
                                command=self._on_clear, width=16)
        clear_btn2.pack(pady=(2, 0))
        self._reg(clear_btn2, "clear_chat_btn")

    # ── image handling ──────────────────────────────────────────

    def _attach_images(self):
        paths = filedialog.askopenfilenames(
            title=L("select_images_title"),
            filetypes=[(L("image_filetypes"), "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                       (L("all_files"), "*.*")])
        if paths:
            for p in paths:
                if p not in self._image_paths:
                    self._image_paths.append(p)
            self._update_image_label()

    def _clear_images(self):
        self._image_paths.clear()
        self._update_image_label()

    def _update_image_label(self):
        if not self._image_paths:
            self._img_label.config(text="")
        else:
            names = [p.split("/")[-1].split("\\")[-1] for p in self._image_paths]
            self._img_label.config(text=", ".join(names))

    # ── tool editor ─────────────────────────────────────────────

    def _add_tool_row(self, name="", desc="", params="{}"):
        row_frame = ttk.Frame(self._tool_rows_frame)
        row_frame.pack(fill=tk.X, pady=1)

        name_var = tk.StringVar(value=name)
        desc_var = tk.StringVar(value=desc)

        ttk.Label(row_frame, text=L("tool_name_label"), width=5).pack(side=tk.LEFT)
        ttk.Entry(row_frame, textvariable=name_var, width=14).pack(side=tk.LEFT, padx=2)
        ttk.Label(row_frame, text=L("tool_desc_label"), width=5).pack(side=tk.LEFT)
        ttk.Entry(row_frame, textvariable=desc_var, width=18).pack(side=tk.LEFT, padx=2)
        ttk.Label(row_frame, text=L("tool_params_label"), width=10).pack(side=tk.LEFT)

        params_text = tk.Text(row_frame, height=3, width=30, font=("Consolas", 9))
        params_text.insert("1.0", params)
        params_text.pack(side=tk.LEFT, padx=2)

        def _remove(rf=row_frame):
            rf.destroy()
            self._rebuild_tools_list()

        ttk.Button(row_frame, text="X", width=2, command=_remove).pack(side=tk.LEFT, padx=2)

        self._rebuild_tools_list()

    def _clear_tools(self):
        for w in self._tool_rows_frame.winfo_children():
            w.destroy()
        self._tools.clear()

    def _rebuild_tools_list(self):
        self._tools.clear()
        for row_frame in self._tool_rows_frame.winfo_children():
            children = [c for c in row_frame.winfo_children() if isinstance(c, (ttk.Entry, tk.Text))]
            if len(children) < 3:
                continue
            name_widget = children[0]
            desc_widget = children[1]
            params_widget = children[2]
            name = name_widget.get() if hasattr(name_widget, 'get') else ""
            desc = desc_widget.get() if hasattr(desc_widget, 'get') else ""
            params_str = ""
            if isinstance(params_widget, tk.Text):
                params_str = params_widget.get("1.0", tk.END).strip()
            if not name:
                continue
            try:
                params = json.loads(params_str) if params_str else {}
            except Exception:
                params = {"type": "object", "properties": {}}
            if not isinstance(params, dict):
                params = {"type": "object", "properties": {}}
            self._tools.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": desc,
                    "parameters": params,
                }
            })

    # ── misc ────────────────────────────────────────────────────

    def _copy_api_url(self):
        host = self.config.get("server_host", "127.0.0.1")
        port = self.config.get("server_port", 8080)
        url = f"http://{host}:{port}/v1"
        self.clipboard_clear()
        self.clipboard_append(url)
        self.update_status(L("copied_status", url))

    def _on_clear(self):
        self._image_paths.clear()
        self._update_image_label()
        self._on_clear_cb()

    # ── tool result input ───────────────────────────────────────

    def show_tool_result_input(self, tool_calls: list[dict]):
        names = [tc.get("function", {}).get("name", "unknown")
                 for tc in tool_calls]
        self._tool_result_label.config(
            text=L("tool_called_msg", ", ".join(names)))
        self._tool_result_text.delete("1.0", tk.END)
        self._tool_result_frame.pack(fill=tk.X, pady=(0, 4), before=self._input_text.master)
        self._tool_result_shown = True

    def hide_tool_result_input(self):
        self._tool_result_frame.pack_forget()
        self._tool_result_shown = False

    def _hide_tool_result(self):
        self.hide_tool_result_input()

    def get_tool_result(self) -> str:
        return self._tool_result_text.get("1.0", tk.END).strip()

    def _on_tool_result_submit(self):
        if self._on_submit_tool_result:
            self._on_submit_tool_result()
