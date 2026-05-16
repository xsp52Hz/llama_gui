"""
Hover tooltip for tkinter widgets, with locale support.
Pass a locale key; the tip auto-updates when language changes.
"""

import tkinter as tk

from llama_gui.locale import L, Locale


class ToolTip:
    def __init__(self, widget: tk.Widget, locale_key: str, delay_ms: int = 400):
        self.widget = widget
        self.locale_key = locale_key
        self.delay_ms = delay_ms
        self._tip_win = None
        self._after_id = None
        widget.bind("<Enter>", self._schedule)
        widget.bind("<Leave>", self._hide)
        widget.bind("<ButtonPress>", self._hide)
        Locale.listen(self._on_locale)

    def _on_locale(self):
        if self._tip_win is not None:
            self._hide()
            self._show()

    def _schedule(self, _event=None):
        self._after_id = self.widget.after(self.delay_ms, self._show)

    def _show(self):
        if self._tip_win is not None:
            return
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4

        self._tip_win = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=L(self.locale_key), justify=tk.LEFT,
                         background="#ffffe6", foreground="#333333",
                         font=("Microsoft YaHei UI", 8),
                         borderwidth=1, relief="solid")
        label.pack(padx=1, pady=1)

    def _hide(self, _event=None):
        if self._after_id:
            self.widget.after_cancel(self._after_id)
            self._after_id = None
        if self._tip_win:
            self._tip_win.destroy()
            self._tip_win = None
