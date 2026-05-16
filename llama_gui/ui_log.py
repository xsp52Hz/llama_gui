"""
Server Log tab: real-time display of llama-server stdout/stderr output.
Bilingual — UI labels update on language toggle.
"""

import tkinter as tk
from tkinter import ttk

from llama_gui.locale import L, Locale


class ServerLogTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=5)
        self._server = None
        self._last_line_count = 0
        self._poll_id = None
        self._l10n: list = []
        self._build()
        Locale.listen(self._apply_locale)

    def _reg(self, widget, key):
        self._l10n.append((lambda t, w=widget: w.config(text=t), key))

    def _apply_locale(self):
        for setter, key in self._l10n:
            setter(L(key))

    # ── public API ──────────────────────────────────────────────

    def set_server(self, server):
        self._server = server
        if server and not self._poll_id:
            self._start_polling()

    def clear_server(self):
        self._server = None
        self._last_line_count = 0
        if self._poll_id:
            self.after_cancel(self._poll_id)
            self._poll_id = None

    # ── UI ──────────────────────────────────────────────────────

    def _build(self):
        toolbar = ttk.Frame(self)
        toolbar.pack(fill=tk.X, pady=(0, 4))

        title_lbl = ttk.Label(toolbar, text=L("log_title"), font=("", 8, "italic"))
        title_lbl.pack(side=tk.LEFT)
        self._reg(title_lbl, "log_title")

        self._auto_scroll_var = tk.BooleanVar(value=True)
        as_cb = ttk.Checkbutton(toolbar, text=L("auto_scroll"),
                                variable=self._auto_scroll_var)
        as_cb.pack(side=tk.RIGHT, padx=2)
        self._reg(as_cb, "auto_scroll")

        clear_btn = ttk.Button(toolbar, text=L("clear_log"), command=self._clear, width=7)
        clear_btn.pack(side=tk.RIGHT, padx=2)
        self._reg(clear_btn, "clear_log")

        self._text = tk.Text(self, wrap=tk.WORD, state=tk.DISABLED,
                             font=("Consolas", 9), bg="#1e1e1e", fg="#d4d4d4",
                             borderwidth=0, highlightthickness=0)
        scroll = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._text.yview)
        self._text.configure(yscrollcommand=scroll.set)
        self._text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self._text.tag_config("cmd", foreground="#569cd6")
        self._text.tag_config("error", foreground="#f44747")
        self._text.tag_config("ready", foreground="#4ec9b0")

    # ── polling ─────────────────────────────────────────────────

    def _start_polling(self):
        self._poll()

    def _poll(self):
        if not self._server:
            self._poll_id = None
            return

        log = self._server.log_text
        lines = log.split("\n") if log else []
        new_lines = lines[self._last_line_count:]
        if new_lines:
            self._last_line_count = len(lines)
            self._text.config(state=tk.NORMAL)
            for line in new_lines:
                error_tag = L("log_error_tag")
                cmd_tag = L("log_cmd_tag")
                ready_tag = L("log_ready_tag")
                if error_tag in line or "[ERROR]" in line or "[Error:" in line:
                    self._text.insert(tk.END, line + "\n", "error")
                elif cmd_tag in line or "[CMD]" in line:
                    self._text.insert(tk.END, line + "\n", "cmd")
                elif ready_tag in line or "Server running on" in line:
                    self._text.insert(tk.END, line + "\n", "ready")
                else:
                    self._text.insert(tk.END, line + "\n")
            if self._auto_scroll_var.get():
                self._text.see(tk.END)
            self._text.config(state=tk.DISABLED)

        self._poll_id = self.after(500, self._poll)

    def _clear(self):
        self._last_line_count = 0
        self._text.config(state=tk.NORMAL)
        self._text.delete("1.0", tk.END)
        self._text.config(state=tk.DISABLED)
