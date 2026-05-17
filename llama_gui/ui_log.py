"""
Server Log tab: real-time display of llama-server stdout/stderr output.
Includes toggleable advanced-acceleration info panel.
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
        self._info_visible = False
        self._build()
        Locale.listen(self._apply_locale)

    def _reg(self, widget, key):
        self._l10n.append((lambda t, w=widget: w.config(text=t), key))

    def _apply_locale(self):
        for setter, key in self._l10n:
            setter(L(key))
        # The info button text depends on panel state
        self._info_btn.config(text=L("info_hide" if self._info_visible else "info_show"))
        # Refresh info panel text when locale changes
        if self._info_visible:
            self._refresh_info_text()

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

        self._info_btn = ttk.Button(toolbar, text=L("info_show"),
                                    command=self._toggle_info, width=14)
        self._info_btn.pack(side=tk.RIGHT, padx=2)
        # Button text managed manually in _apply_locale (depends on panel state)

        # ── Info panel (hidden by default) ─────────────────────
        self._info_frame = ttk.Frame(self, padding=8)
        # Don't pack yet — toggled via _toggle_info()

        info_text = tk.Text(self._info_frame, wrap=tk.WORD, height=18,
                            font=("Microsoft YaHei UI", 9),
                            bg="#252526", fg="#cccccc",
                            borderwidth=0, highlightthickness=0,
                            state=tk.DISABLED)
        info_text.pack(fill=tk.X)
        self._info_text = info_text

        # Configure tags for styling
        self._info_text.tag_config("title", font=("Microsoft YaHei UI", 10, "bold"),
                                   foreground="#4ec9b0")
        self._info_text.tag_config("heading", font=("Microsoft YaHei UI", 9, "bold"),
                                   foreground="#569cd6")
        self._info_text.tag_config("bullet", foreground="#dcdcaa")
        self._info_text.tag_config("warn", foreground="#f44747")
        self._info_text.tag_config("url", foreground="#3794ff", underline=True)

        # ── Log text ───────────────────────────────────────────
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

    def _toggle_info(self):
        if self._info_visible:
            self._info_frame.pack_forget()
            self._info_visible = False
            self._info_btn.config(text=L("info_show"))
        else:
            self._info_frame.pack(fill=tk.X, pady=(0, 4), before=self._text)
            self._info_visible = True
            self._info_btn.config(text=L("info_hide"))
            self._refresh_info_text()

    def _refresh_info_text(self):
        self._info_text.config(state=tk.NORMAL)
        self._info_text.delete("1.0", tk.END)

        # Title
        self._info_text.insert(tk.END, L("info_title") + "\n\n", "title")

        # TurboQuant
        self._info_text.insert(tk.END, "TurboQuant / TCQ\n", "heading")
        self._info_text.insert(tk.END, L("info_turboquant") + "\n\n")

        # DFlash
        self._info_text.insert(tk.END, "DFlash\n", "heading")
        self._info_text.insert(tk.END, L("info_dflash") + "\n\n")

        # CopySpec
        self._info_text.insert(tk.END, "CopySpec\n", "heading")
        self._info_text.insert(tk.END, L("info_copyspec") + "\n\n")

        # Fork note
        self._info_text.insert(tk.END, L("info_fork_note") + "\n\n", "warn")

        self._info_text.config(state=tk.DISABLED)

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
