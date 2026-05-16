"""
Rich tk.Text-based chat display with tagged rendering.
Bilingual — labels update on language toggle.
"""

import tkinter as tk
from tkinter import ttk

from llama_gui.locale import L, Locale


class ChatDisplay(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.text = tk.Text(
            self,
            wrap=tk.WORD,
            state=tk.DISABLED,
            font=("Microsoft YaHei UI", 10),
            borderwidth=0,
            highlightthickness=0,
        )
        scroll = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self._thinking_active = False
        self._tool_active = False
        self._setup_tags()

    def _setup_tags(self):
        self.text.tag_config("user", foreground="#2a7d4f", lmargin1=10, lmargin2=10,
                             font=("Microsoft YaHei UI", 10, "bold"))
        self.text.tag_config("assistant", foreground="#1a1a1a", lmargin1=10, lmargin2=10)
        self.text.tag_config("thinking", foreground="#888888",
                             font=("Microsoft YaHei UI", 9, "italic"))
        self.text.tag_config("thinking_label", foreground="#666666",
                             font=("Microsoft YaHei UI", 8, "bold"))
        self.text.tag_config("tool_call", foreground="#0066cc",
                             font=("Consolas", 9))
        self.text.tag_config("tool_label", foreground="#004499",
                             font=("Microsoft YaHei UI", 9, "bold"))
        self.text.tag_config("tool_result", foreground="#006600",
                             font=("Consolas", 9))
        self.text.tag_config("error", foreground="#cc0000")
        self.text.tag_config("system", foreground="#999999",
                             font=("Microsoft YaHei UI", 9, "italic"))
        self.text.tag_config("info", foreground="#888888",
                             font=("Microsoft YaHei UI", 8))

    # ── public API ──────────────────────────────────────────────

    def append_separator(self):
        self._insert("\n" + "─" * 50 + "\n", "info")

    def append_user_message(self, text: str):
        self.append_separator()
        self._insert(f"{L('you_label')}: {text}\n\n", "user")
        self._insert(f"{L('assistant_label')}: ", "assistant")

    def append_content_delta(self, delta: str):
        self._insert(delta, "assistant")

    def start_thinking(self):
        if self._thinking_active:
            return
        self._thinking_active = True
        self._insert(f"\n{L('thinking_label')}\n", "thinking_label")

    def append_thinking_delta(self, delta: str):
        if not self._thinking_active:
            self.start_thinking()
        self._insert(delta, "thinking")

    def end_thinking(self):
        if not self._thinking_active:
            return
        self._thinking_active = False
        self._insert("\n", "assistant")

    def start_tool_call(self, name: str, call_id: str = ""):
        self._tool_active = True
        self._insert(f"\n{L('tool_label', name)}\n", "tool_label")
        self._insert(f"{L('call_id_label', call_id)}\n", "info") if call_id else None

    def append_tool_args_delta(self, delta: str):
        self._insert(delta, "tool_call")

    def end_tool_call(self):
        self._tool_active = False
        self._insert("\n", "assistant")

    def append_tool_result(self, result: str):
        self._insert(f"{L('result_label')}\n", "tool_label")
        self._insert(f"{result}\n", "tool_result")

    def append_error(self, msg: str):
        self._insert(f"\n{L('error_label', msg)}\n", "error")

    def append_system(self, msg: str):
        self._insert(f"{msg}\n", "system")

    def append_info(self, msg: str):
        self._insert(f"{msg}\n", "info")

    def append_image_placeholder(self, filename: str):
        self._insert(f"{L('image_label', filename)}\n", "info")

    def clear(self):
        self.text.config(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.config(state=tk.DISABLED)
        self._thinking_active = False
        self._tool_active = False

    # ── internal ────────────────────────────────────────────────

    def _insert(self, text: str, tag: str = ""):
        self.text.config(state=tk.NORMAL)
        if tag:
            self.text.insert(tk.END, text, tag)
        else:
            self.text.insert(tk.END, text)
        self.text.see(tk.END)
        self.text.config(state=tk.DISABLED)
