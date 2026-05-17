"""
Parameters tab: all server configuration organized into collapsible sections.
Bilingual — every label/tooltip updates on language toggle.
"""

import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Callable

from llama_gui.locale import L, Locale
from llama_gui.server_manager import list_available_devices, scan_gguf_files
from llama_gui.tooltip import ToolTip


class ParamsTab(ttk.Frame):
    def __init__(self, parent, config: dict, on_save: Callable, on_restart: Callable,
                 on_model_path_change: Callable[[str], None] | None = None,
                 on_load_model: Callable[[str], None] | None = None,
                 on_unload_model: Callable[[str], None] | None = None):
        super().__init__(parent)
        self.config = config
        self._on_save = on_save
        self._on_restart = on_restart
        self._on_model_path_change = on_model_path_change
        self._on_load_model = on_load_model
        self._on_unload_model = on_unload_model
        self._l10n: list = []  # (setter_callable, locale_key)
        self._heading_widgets: list[ttk.Label] = []
        self._build()
        Locale.listen(self._apply_locale)

    def _apply_locale(self):
        for setter, key in self._l10n:
            setter(L(key))
        for lbl in self._heading_widgets:
            lbl.config(font=("Microsoft YaHei UI" if Locale.get() == "zh" else "", 10, "bold"))

    def _build(self):
        canvas = tk.Canvas(self, borderwidth=0, highlightthickness=0)
        scroll = ttk.Scrollbar(self, orient=tk.VERTICAL, command=canvas.yview)
        self._inner = ttk.Frame(canvas)

        self._inner.bind("<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self._inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        def _mw(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _mw))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

        self._build_sections(self._inner)

    def _build_sections(self, p):
        self._section_model(p)
        self._section_capabilities(p)
        self._section_thinking(p)
        self._section_sampling(p)
        self._section_performance(p)
        self._section_gpu(p)
        self._section_server_features(p)
        self._section_cache(p)
        self._section_model_loading(p)
        self._section_speculative(p)
        self._section_command(p)
        self._section_buttons(p)

    # ── l10n helper ─────────────────────────────────────────────

    def _reg(self, widget, key):
        """Register a widget whose text should update on locale change."""
        self._l10n.append((lambda t, w=widget: w.config(text=t), key))

    # ── helpers ─────────────────────────────────────────────────

    def _lbl(self, p, key, row, col=0, **kw):
        lbl = ttk.Label(p, text=L(key))
        lbl.grid(row=row, column=col, sticky=tk.W, pady=2, **kw)
        self._reg(lbl, key)
        return lbl

    def _entry(self, p, key, row, col=1, width=40):
        var = tk.StringVar(value=str(self.config.get(key, "")))
        e = ttk.Entry(p, textvariable=var, width=width)
        e.grid(row=row, column=col, sticky=tk.W, padx=5)
        var.trace_add("write", lambda *a, k=key, v=var: self._set(k, v.get()))
        return var, e

    def _labeled_entry(self, p, label_key, key, row, tip_key="", width=30):
        self._lbl(p, label_key, row, 0)
        var, e = self._entry(p, key, row, 1, width=width)
        if tip_key:
            ToolTip(e, tip_key)
        return var

    def _file(self, p, label_key, key, row, tip_key="", title_key="params_select_exe",
              ftypes_keys=None):
        if ftypes_keys is None:
            ftypes_keys = [("params_filetype_all", "*.*")]
        self._lbl(p, label_key, row, 0)
        var = tk.StringVar(value=str(self.config.get(key, "")))
        e = ttk.Entry(p, textvariable=var, width=40)
        e.grid(row=row, column=1, sticky=tk.W, padx=5)

        def _browse():
            ftypes = [(L(tk), pat) for tk, pat in ftypes_keys]
            path = filedialog.askopenfilename(title=L(title_key), filetypes=ftypes)
            if path:
                var.set(path)
                self._set(key, path)

        btn = ttk.Button(p, text=L("params_browse"), command=_browse, width=6)
        btn.grid(row=row, column=2, sticky=tk.W)
        self._reg(btn, "params_browse")
        var.trace_add("write", lambda *a, k=key, v=var: self._set(k, v.get()))
        if tip_key:
            ToolTip(e, tip_key)

    def _dir(self, p, label_key, key, row, tip_key=""):
        self._lbl(p, label_key, row, 0)
        var = tk.StringVar(value=str(self.config.get(key, "")))
        e = ttk.Entry(p, textvariable=var, width=40)
        e.grid(row=row, column=1, sticky=tk.W, padx=5)

        def _browse():
            path = filedialog.askdirectory(title=L(label_key))
            if path:
                var.set(path)
                self._set(key, path)

        btn = ttk.Button(p, text=L("params_browse"), command=_browse, width=6)
        btn.grid(row=row, column=2, sticky=tk.W)
        self._reg(btn, "params_browse")
        var.trace_add("write", lambda *a, k=key, v=var: self._set(k, v.get()))
        if tip_key:
            ToolTip(e, tip_key)

    def _check(self, p, label_key, key, row, tip_key=""):
        var = tk.BooleanVar(value=bool(self.config.get(key, False)))
        cb = ttk.Checkbutton(p, text=L(label_key), variable=var,
                        command=lambda k=key, v=var: self._set(k, v.get())
                        )
        cb.grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=1)
        self._reg(cb, label_key)
        if tip_key:
            ToolTip(cb, tip_key)
        return var

    def _combo(self, p, label_key, key, row, values, tip_key="", width=12):
        self._lbl(p, label_key, row, 0)
        var = tk.StringVar(value=str(self.config.get(key, values[0])))
        cb = ttk.Combobox(p, textvariable=var, values=values,
                          state="readonly", width=width)
        cb.grid(row=row, column=1, sticky=tk.W, padx=5)
        var.trace_add("write", lambda *a, k=key, v=var: self._set(k, v.get()))
        if tip_key:
            ToolTip(cb, tip_key)
        return var

    def _spin(self, p, label_key, key, row, lo, hi, tip_key="", width=8):
        self._lbl(p, label_key, row, 0)
        cur = self.config.get(key, lo)
        var = tk.IntVar(value=int(cur))
        sb = ttk.Spinbox(p, textvariable=var, from_=lo, to=hi, width=width)
        sb.grid(row=row, column=1, sticky=tk.W, padx=5)
        var.trace_add("write",
            lambda *a, k=key, v=var:
                self._set(k, int(v.get()) if v.get() else lo))
        if tip_key:
            ToolTip(sb, tip_key)
        return var

    def _scale(self, p, label_key, key, row, lo, hi, step, tip_key=""):
        self._lbl(p, label_key, row, 0)
        cur = self.config.get(key, lo)
        is_float = isinstance(lo, float) or isinstance(cur, float)
        var = tk.DoubleVar() if is_float else tk.IntVar()
        var.set(cur)
        sc = ttk.Scale(p, from_=lo, to=hi, variable=var,
                  orient=tk.HORIZONTAL, length=240)
        sc.grid(row=row, column=1, sticky=tk.W, padx=5)
        val_lbl = ttk.Label(p, textvariable=var, width=7)
        val_lbl.grid(row=row, column=2, sticky=tk.W)
        var.trace_add("write", lambda *a, k=key, v=var: self._set(k, v.get()))
        if tip_key:
            ToolTip(sc, tip_key)

    def _heading(self, p, key, row):
        lbl = ttk.Label(p, text=L(key), font=("Microsoft YaHei UI", 10, "bold"))
        lbl.grid(row=row, column=0, columnspan=4, sticky=tk.W, pady=(14, 4))
        self._reg(lbl, key)
        self._heading_widgets.append(lbl)
        return row + 1

    def _set(self, key, value):
        self.config[key] = value

    # ── sections ────────────────────────────────────────────────

    def _section_model(self, p):
        row = self._heading(p, "sect_model", 0)
        self._file(p, "lbl_server_path", "server_path", row,
                    "tip_server_path", "params_select_exe",
                    [("params_filetype_exe", "*.exe"), ("params_filetype_all", "*.*")])
        row += 1
        # Model path — combobox with browse + scan
        self._lbl(p, "lbl_model_path", row, 0)
        mp_var = tk.StringVar(value=str(self.config.get("model_path", "")))
        mp_combo = ttk.Combobox(p, textvariable=mp_var, width=50)
        mp_combo.grid(row=row, column=1, sticky=tk.W, padx=5)
        def _on_mp_change(*a):
            val = mp_var.get()
            self._set("model_path", val)
            if self._on_model_path_change:
                self._on_model_path_change(val)
        mp_var.trace_add("write", _on_mp_change)
        ToolTip(mp_combo, "tip_model_path")

        def _browse_model():
            path = filedialog.askopenfilename(
                title=L("params_select_model"),
                filetypes=[(L("params_filetype_gguf"), "*.gguf"), (L("params_filetype_all"), "*.*")])
            if path:
                mp_var.set(path)

        btn1 = ttk.Button(p, text=L("params_browse"), command=_browse_model, width=6)
        btn1.grid(row=row, column=2, sticky=tk.W)
        self._reg(btn1, "params_browse")

        def _scan_model():
            md = self.config.get("models_dir", "").strip()
            if not md or not os.path.isdir(md):
                cur = mp_var.get().strip()
                if cur:
                    md = os.path.dirname(cur)
            files = scan_gguf_files(md) if md else []
            if files:
                mp_combo["values"] = files
                mp_combo["height"] = min(16, len(files))
            elif md:
                messagebox.showinfo(L("scan_devices_title"), L("no_models_available"))

        btn2 = ttk.Button(p, text=L("params_scan_devices"), command=_scan_model, width=8)
        btn2.grid(row=row, column=3, sticky=tk.W)
        self._reg(btn2, "params_scan_devices")

        def _load_current():
            val = mp_var.get().strip()
            if self._on_load_model and val:
                self._on_load_model(val)

        btn3 = ttk.Button(p, text=L("load_model_btn"), command=_load_current, width=10)
        btn3.grid(row=row, column=4, sticky=tk.W, padx=2)
        self._reg(btn3, "load_model_btn")

        def _unload_current():
            val = mp_var.get().strip()
            if self._on_unload_model and val:
                self._on_unload_model(val)

        btn4 = ttk.Button(p, text=L("unload_model_btn"), command=_unload_current, width=10)
        btn4.grid(row=row, column=5, sticky=tk.W, padx=2)
        self._reg(btn4, "unload_model_btn")
        row += 1
        self._dir(p, "lbl_models_dir", "models_dir", row, "tip_models_dir")
        row += 1
        self._check(p, "lbl_autoload", "autoload_models", row, "tip_autoload")
        row += 1
        # mmproj — combobox with browse + scan
        self._lbl(p, "lbl_mmproj_path", row, 0)
        mmproj_var = tk.StringVar(value=str(self.config.get("mmproj_path", "")))
        mmproj_combo = ttk.Combobox(p, textvariable=mmproj_var, width=36)
        mmproj_combo.grid(row=row, column=1, sticky=tk.W, padx=5)
        mmproj_var.trace_add("write",
            lambda *a, k="mmproj_path", v=mmproj_var: self._set(k, v.get()))
        ToolTip(mmproj_combo, "tip_mmproj_path")

        def _browse_mmproj():
            path = filedialog.askopenfilename(
                title=L("params_select_mmproj"),
                filetypes=[(L("params_filetype_ggufs"), "*.gguf"), (L("params_filetype_all"), "*.*")])
            if path:
                mmproj_var.set(path)

        browse_btn = ttk.Button(p, text=L("params_browse"), command=_browse_mmproj, width=6)
        browse_btn.grid(row=row, column=2, sticky=tk.W)
        self._reg(browse_btn, "params_browse")

        def _scan_mmproj():
            md = self.config.get("models_dir", "").strip()
            if not md or not os.path.isdir(md):
                cur = mmproj_var.get().strip()
                if cur:
                    md = os.path.dirname(cur)
            files = scan_gguf_files(md, pattern="mmproj") if md else []
            if files:
                mmproj_combo["values"] = files
                mmproj_combo["height"] = min(12, len(files))
            elif md:
                messagebox.showinfo(L("scan_devices_title"), L("no_models_available"))

        scan_btn = ttk.Button(p, text=L("params_scan_devices"), command=_scan_mmproj, width=8)
        scan_btn.grid(row=row, column=3, sticky=tk.W)
        self._reg(scan_btn, "params_scan_devices")
        row += 1
        self._spin(p, "lbl_server_port", "server_port", row, 1024, 65535, "tip_server_port")
        row += 1
        self._combo(p, "lbl_server_host", "server_host", row,
                     ["127.0.0.1", "0.0.0.0"], "tip_server_host")
        row += 1
        self._labeled_entry(p, "lbl_extra_path", "extra_path", row, "tip_extra_path", width=50)
        row += 1
        self._labeled_entry(p, "lbl_api_key", "api_key", row, "tip_api_key", width=30)

    def _section_capabilities(self, p):
        row = self._heading(p, "sect_capabilities", 12)
        self._check(p, "lbl_vision", "vision_enabled", row, "tip_vision")
        row += 1
        self._check(p, "lbl_thinking", "thinking_enabled", row, "tip_thinking")
        row += 1
        self._check(p, "lbl_tool_calling", "tool_calling_enabled", row, "tip_tool_calling")
        row += 1
        self._check(p, "lbl_use_jinja", "use_jinja", row, "tip_use_jinja")

    def _section_thinking(self, p):
        row = self._heading(p, "sect_thinking", 18)
        self._combo(p, "lbl_reasoning_format", "reasoning_format", row,
                     ["deepseek", "auto", "none"], "tip_reasoning_format")
        row += 1
        self._combo(p, "lbl_reasoning_mode", "reasoning_mode", row,
                     ["auto", "on", "off"], "tip_reasoning_mode")
        row += 1
        self._scale(p, "lbl_reasoning_budget", "reasoning_budget",
                    row, -1, 32768, 256, "tip_reasoning_budget")

    def _section_sampling(self, p):
        row = self._heading(p, "sect_sampling", 23)
        self._scale(p, "lbl_temperature", "temperature", row, 0.0, 2.0, 0.05, "tip_temperature")
        row += 1
        self._scale(p, "lbl_top_p", "top_p", row, 0.0, 1.0, 0.05, "tip_top_p")
        row += 1
        self._scale(p, "lbl_top_k", "top_k", row, 1, 200, 1, "tip_top_k")
        row += 1
        self._scale(p, "lbl_max_tokens", "max_tokens", row, 64, 32768, 32, "tip_max_tokens")
        row += 1
        self._scale(p, "lbl_context_size", "context_size", row, 512, 1048576, 512, "tip_context_size")
        row += 1
        self._scale(p, "lbl_ngl", "ngl", row, 0, 999, 1, "tip_ngl")
        row += 1
        self._scale(p, "lbl_threads", "threads", row, 1, 64, 1, "tip_threads")
        row += 1
        self._scale(p, "lbl_repeat_penalty", "repeat_penalty", row, 1.0, 2.0, 0.05, "tip_repeat_penalty")
        row += 1
        self._scale(p, "lbl_seed", "seed", row, -1, 99999, 1, "tip_seed")

    def _section_performance(self, p):
        row = self._heading(p, "sect_performance", 34)
        self._spin(p, "lbl_batch_size", "batch_size", row, 32, 32768, "tip_batch_size")
        row += 1
        self._spin(p, "lbl_ubatch_size", "ubatch_size", row, 32, 32768, "tip_ubatch_size")
        row += 1
        self._combo(p, "lbl_flash_attn", "flash_attn", row,
                     ["auto", "on", "off"], "tip_flash_attn")
        row += 1
        self._combo(p, "lbl_cache_type_k", "cache_type_k", row,
                     ["", "f16", "q8_0", "q4_0", "q2_K",
                      "turbo4", "turbo3_tcq", "turbo3", "turbo2_tcq", "turbo2"],
                     "tip_cache_type_k", width=12)
        row += 1
        self._combo(p, "lbl_cache_type_v", "cache_type_v", row,
                     ["", "f16", "q8_0", "q4_0", "q2_K",
                      "turbo4", "turbo3_tcq", "turbo3", "turbo2_tcq", "turbo2"],
                     "tip_cache_type_v", width=12)
        row += 1
        self._check(p, "lbl_mlock", "mlock", row, "tip_mlock")
        row += 1
        self._check(p, "lbl_no_mmap", "no_mmap", row, "tip_no_mmap")

    def _section_gpu(self, p):
        row = self._heading(p, "sect_gpu", 43)
        # Device field with Scan button
        self._lbl(p, "lbl_device", row, 0)
        dev_var = tk.StringVar(value=str(self.config.get("device", "")))
        dev_entry = ttk.Entry(p, textvariable=dev_var, width=30)
        dev_entry.grid(row=row, column=1, sticky=tk.W, padx=5)
        dev_var.trace_add("write",
            lambda *a, k="device", v=dev_var: self._set(k, v.get()))
        ToolTip(dev_entry, "tip_device")
        scan_btn = ttk.Button(p, text=L("params_scan_devices"),
            command=lambda: self._scan_devices(dev_var), width=8)
        scan_btn.grid(row=row, column=2, sticky=tk.W)
        self._reg(scan_btn, "params_scan_devices")
        row += 1
        self._combo(p, "lbl_split_mode", "split_mode", row,
                     ["layer", "row", "tensor", "none"], "tip_split_mode")
        row += 1
        self._labeled_entry(p, "lbl_tensor_split", "tensor_split", row, "tip_tensor_split", width=30)
        row += 1
        self._spin(p, "lbl_main_gpu", "main_gpu", row, 0, 8, "tip_main_gpu")
        row += 1
        self._check(p, "lbl_kv_offload", "kv_offload", row, "tip_kv_offload")
        row += 1
        self._check(p, "lbl_cpu_moe", "cpu_moe", row, "tip_cpu_moe")

    def _section_server_features(self, p):
        row = self._heading(p, "sect_server_features", 51)
        self._check(p, "lbl_embedding", "embedding", row, "tip_embedding")
        row += 1
        self._check(p, "lbl_reranking", "reranking", row, "tip_reranking")
        row += 1
        self._check(p, "lbl_metrics", "metrics", row, "tip_metrics")
        row += 1
        self._check(p, "lbl_props", "props", row, "tip_props")
        row += 1
        self._check(p, "lbl_slots_endpoint", "slots_endpoint", row, "tip_slots_endpoint")
        row += 1
        self._check(p, "lbl_cont_batching", "cont_batching", row, "tip_cont_batching")
        row += 1
        self._spin(p, "lbl_threads_http", "threads_http", row, 0, 256, "tip_threads_http")
        row += 1
        self._spin(p, "lbl_parallel_slots", "parallel_slots", row, 0, 64, "tip_parallel_slots")
        row += 1
        self._spin(p, "lbl_server_timeout", "server_timeout", row, 10, 3600, "tip_server_timeout")

    def _section_cache(self, p):
        row = self._heading(p, "sect_cache", 62)
        self._check(p, "lbl_cache_prompt", "cache_prompt", row, "tip_cache_prompt")
        row += 1
        self._check(p, "lbl_context_shift", "context_shift", row, "tip_context_shift")
        row += 1
        self._spin(p, "lbl_cache_reuse", "cache_reuse", row, 0, 65536, "tip_cache_reuse")
        row += 1
        self._spin(p, "lbl_cache_ram", "cache_ram", row, -1, 65536, "tip_cache_ram")
        row += 1
        self._check(p, "lbl_no_cache_idle", "no_cache_idle_slots", row, "tip_no_cache_idle")

    def _section_model_loading(self, p):
        row = self._heading(p, "sect_model_loading", 69)
        self._labeled_entry(p, "lbl_model_url", "model_url", row, "tip_model_url", width=45)
        row += 1
        self._labeled_entry(p, "lbl_hf_repo", "hf_repo", row, "tip_hf_repo", width=45)
        row += 1
        self._labeled_entry(p, "lbl_hf_file", "hf_file", row, "tip_hf_file", width=45)
        row += 1
        self._labeled_entry(p, "lbl_hf_token", "hf_token", row, "tip_hf_token", width=45)
        row += 1
        self._labeled_entry(p, "lbl_model_alias", "model_alias", row, "tip_model_alias", width=30)
        row += 1
        self._labeled_entry(p, "lbl_lora", "lora", row, "tip_lora", width=45)

    def _section_speculative(self, p):
        row = self._heading(p, "sect_speculative", 77)
        self._combo(p, "lbl_spec_type", "spec_type", row,
                     ["none", "dflash", "copyspec", "draft-simple", "draft-eagle3", "draft-mtp",
                      "ngram-simple", "ngram-map-k", "ngram-map-k4v",
                      "ngram-mod", "ngram-cache"], "tip_spec_type")
        row += 1
        self._spin(p, "lbl_draft_n_max", "spec_draft_n_max", row, 1, 16, "tip_draft_n_max")
        row += 1
        self._spin(p, "lbl_draft_n_min", "spec_draft_n_min", row, 1, 8, "tip_draft_n_min")
        row += 1
        self._file(p, "lbl_model_draft", "model_draft", row,
                    "tip_model_draft", "params_select_model",
                    [("params_filetype_gguf", "*.gguf"), ("params_filetype_all", "*.*")])
        row += 1
        self._spin(p, "lbl_draft_ngl", "spec_draft_ngl", row, -1, 999, "tip_draft_ngl")
        row += 1
        self._scale(p, "lbl_draft_p_min", "spec_draft_p_min", row, 0.0, 1.0, 0.05, "tip_draft_p_min")

    def _section_command(self, p):
        row = self._heading(p, "sect_command", 82)

        # Checkbox: use custom command
        custom_var = tk.BooleanVar(value=bool(self.config.get("custom_cmd", "")))
        cb = ttk.Checkbutton(p, text=L("lbl_use_custom_cmd"), variable=custom_var,
                       command=lambda: self._toggle_custom_cmd(custom_var.get()))
        cb.grid(row=row, column=0, columnspan=4, sticky=tk.W, pady=1)
        self._reg(cb, "lbl_use_custom_cmd")
        ToolTip(cb, "tip_custom_cmd")
        row += 1

        # Text widget for command preview/edit
        cmd_frame = ttk.Frame(p)
        cmd_frame.grid(row=row, column=0, columnspan=4, sticky=tk.EW, pady=2)

        self._cmd_text = tk.Text(cmd_frame, height=4, width=72, wrap=tk.WORD,
                                 font=("Consolas", 9), state=tk.DISABLED)
        scroll = ttk.Scrollbar(cmd_frame, command=self._cmd_text.yview)
        self._cmd_text.configure(yscrollcommand=scroll.set)
        self._cmd_text.pack(side=tk.LEFT, fill=tk.X, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        row += 1

        # Refresh preview button
        refresh_btn = ttk.Button(p, text=L("params_preview_cmd"),
                                 command=self._refresh_cmd_preview, width=14)
        refresh_btn.grid(row=row, column=0, sticky=tk.W, pady=2)
        self._reg(refresh_btn, "params_preview_cmd")

        # Store the custom var for later
        self._custom_cmd_var = custom_var
        self._custom_cmd_cb = cb

        # Generate initial preview
        self._refresh_cmd_preview()

    def _generate_cmd_string(self) -> str:
        """Build the full command line string from current config."""
        from llama_gui.server_manager import ServerManager
        dummy_mgr = ServerManager.__new__(ServerManager)
        dummy_mgr.config = self.config
        try:
            args = dummy_mgr._build_args()
        except KeyError:
            return ""
        import shlex
        return " ".join(shlex.quote(str(a)) for a in args)

    def _refresh_cmd_preview(self):
        """Regenerate command preview from current config."""
        if self._custom_cmd_var.get():
            return  # custom mode — don't overwrite user's edits
        cmd = self._generate_cmd_string()
        if cmd:
            self._set_cmd_text(cmd)
            if not self.config.get("custom_cmd"):
                self.config["custom_cmd"] = ""

    def _toggle_custom_cmd(self, enabled: bool):
        if enabled:
            self._cmd_text.configure(state=tk.NORMAL)
            # Copy current preview into editable area if empty
            if not self._cmd_text.get("1.0", "end-1c").strip():
                cmd = self._generate_cmd_string()
                self._set_cmd_text(cmd)
            self._save_custom_cmd()
        else:
            self.config["custom_cmd"] = ""
            self._cmd_text.configure(state=tk.DISABLED)
            self._refresh_cmd_preview()

    def _set_cmd_text(self, text: str):
        state = self._cmd_text.cget("state")
        self._cmd_text.configure(state=tk.NORMAL)
        self._cmd_text.delete("1.0", tk.END)
        self._cmd_text.insert("1.0", text)
        self._cmd_text.configure(state=state)

    def _save_custom_cmd(self):
        if self._custom_cmd_var.get():
            text = self._cmd_text.get("1.0", "end-1c").strip()
            self.config["custom_cmd"] = text
        else:
            self.config["custom_cmd"] = ""

    def _section_buttons(self, p):
        row = 85
        btn_frame = ttk.Frame(p)
        btn_frame.grid(row=row, column=0, columnspan=4, pady=(16, 0))

        def _save_and_save():
            self._save_custom_cmd()
            self._on_save()

        def _restart_and_save():
            self._save_custom_cmd()
            self._on_restart()

        save_btn = ttk.Button(btn_frame, text=L("params_save"), command=_save_and_save, width=14)
        save_btn.pack(side=tk.LEFT, padx=3)
        self._reg(save_btn, "params_save")

        restart_btn = ttk.Button(btn_frame, text=L("params_restart"),
                   command=_restart_and_save, width=20)
        restart_btn.pack(side=tk.LEFT, padx=3)
        self._reg(restart_btn, "params_restart")

    def _scan_devices(self, dev_var: tk.StringVar):
        server_path = self.config.get("server_path", "").strip()
        if not server_path:
            messagebox.showwarning(L("config_title"), L("err_no_server_path"))
            return

        def _do_scan():
            devices = list_available_devices(server_path)
            self.after(0, lambda: self._on_devices_scanned(devices, dev_var))

        threading.Thread(target=_do_scan, daemon=True).start()

    def _on_devices_scanned(self, devices: list[str] | None, dev_var: tk.StringVar):
        if devices is None:
            messagebox.showerror(L("scan_devices_title"), L("scan_devices_none"))
            return
        if not devices:
            messagebox.showinfo(L("scan_devices_title"), L("scan_devices_none"))
            return
        # Build display: show device list, let user pick one
        lines = "\n".join(f"  • {d}" for d in devices)
        msg = f"{L('scan_devices_title')}:\n\n{lines}\n\n{L('tip_device')}"
        messagebox.showinfo(L("scan_devices_title"), msg)
        # Auto-fill if only one device
        if len(devices) == 1:
            dev_var.set(devices[0])
