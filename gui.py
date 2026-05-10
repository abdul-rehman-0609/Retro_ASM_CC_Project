"""
RetroASM - GUI Frontend

Ported from "retroasm final.py" to preserve the same full interface.
"""

import re
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from lexer import Lexer
from parser import Parser
from codegen import compile_to_rasm, NUM_REGS
from cpu import CPU
from semantic import SemanticAnalyzer


C = {
    "bg_root": "#0a0c10",
    "bg_panel": "#0d1117",
    "bg_card": "#111820",
    "bg_editor": "#080d12",
    "bg_asm": "#06100a",
    "bg_reg": "#0c1018",
    "bg_toolbar": "#0a0c10",
    "green": "#00ff88",
    "green_dim": "#00c060",
    "green_dark": "#004422",
    "amber": "#ffb300",
    "amber_dim": "#cc8800",
    "cyan": "#00e5ff",
    "cyan_dim": "#008899",
    "white": "#e8f4f8",
    "grey": "#4a6070",
    "grey_mid": "#2a3a48",
    "red": "#ff4466",
    "purple": "#bf00ff",
    "border": "#1a2a38",
    "border_hi": "#00ff8833",
}

FONT_MONO = ("Courier New", 11)
FONT_MONO_S = ("Courier New", 10)
FONT_UI_B = ("Courier New", 10, "bold")
FONT_UI_S = ("Courier New", 9)


def _make_crt_button(parent, text, command, accent=False, danger=False):
    fg = C["green"] if accent else (C["red"] if danger else C["cyan"])
    bord = C["green_dim"] if accent else (C["red"] if danger else C["cyan_dim"])

    cv = tk.Canvas(parent, height=34, bg=C["bg_toolbar"], highlightthickness=0, cursor="hand2")

    def _draw(hover=False):
        cv.delete("all")
        w = cv.winfo_width() or 120
        h = 34
        glow = C["green"] if accent else (C["red"] if danger else C["cyan"])
        b = C["green_dark"] if (accent and hover) else (C["bg_card"] if not hover else C["grey_mid"])
        cv.create_rectangle(2, 2, w - 2, h - 2, fill=b, outline=glow if hover else bord, width=1)
        if hover:
            cv.create_rectangle(3, 3, w - 3, h - 3, fill="", outline=glow + "44", width=1)
        cv.create_text(w // 2, h // 2, text=text, fill=glow if hover else fg, font=FONT_UI_B, anchor="center")

    cv.bind("<Enter>", lambda e: _draw(True))
    cv.bind("<Leave>", lambda e: _draw(False))
    cv.bind("<Button-1>", lambda e: command())
    cv.bind("<Configure>", lambda e: _draw(False))
    return cv


def _crt_label(parent, text="", textvariable=None, fg=None, font=None, bg=None, anchor="w", **kw):
    fg = fg or C["green_dim"]
    font = font or FONT_MONO_S
    bg = bg or C["bg_panel"]
    if textvariable:
        return tk.Label(parent, textvariable=textvariable, fg=fg, bg=bg, font=font, anchor=anchor, **kw)
    return tk.Label(parent, text=text, fg=fg, bg=bg, font=font, anchor=anchor, **kw)


class RetroASMGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("RetroASM Studio  //  CS4031 Compiler Construction")
        self.root.geometry("1440x940")
        self.root.minsize(1200, 800)
        self.root.configure(bg=C["bg_root"])

        self.cpu = None
        self.worker_thread = None
        self.last_registers = {f"R{i}": 0 for i in range(NUM_REGS)}
        self.register_labels = {}
        self.register_frames = {}
        self.step_var = tk.StringVar(value="IDLE")
        self.flags_var = tk.StringVar(value="EQ=0  LT=0  GT=0")
        self.output_var = tk.StringVar(value="OUTPUT > []")
        self.example_var = tk.StringVar(value="Example 1")
        self.speed_var = tk.DoubleVar(value=0.20)

        self._blink_state = True
        self._build_ui()
        self._load_example(EXAMPLE_1)
        self._start_blink()

    def _start_blink(self):
        def _blink():
            self._blink_state = not self._blink_state
            c = C["green"] if self._blink_state else C["bg_panel"]
            if hasattr(self, "_cursor_label"):
                self._cursor_label.configure(fg=c)
            self.root.after(530, _blink)

        _blink()

    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)
        self._build_titlebar()
        self._build_main()
        self._build_statusbar()

    def _build_titlebar(self):
        bar = tk.Frame(self.root, bg=C["bg_root"], height=64)
        bar.grid(row=0, column=0, sticky="ew")
        bar.columnconfigure(1, weight=1)

        logo_frame = tk.Frame(bar, bg=C["bg_root"])
        logo_frame.grid(row=0, column=0, padx=(18, 0), pady=10, sticky="w")

        tk.Label(logo_frame, text="▌", fg=C["green"], bg=C["bg_root"], font=("Courier New", 22, "bold")).pack(side="left")
        tk.Label(logo_frame, text=" ", fg=C["green"], bg=C["bg_root"], font=("Courier New", 22, "bold")).pack(side="left")
        tk.Label(logo_frame, text="RetroASM", fg=C["green"], bg=C["bg_root"], font=("Courier New", 22, "bold")).pack(side="left")
        tk.Label(logo_frame, text=" STUDIO", fg=C["amber"], bg=C["bg_root"], font=("Courier New", 22, "bold")).pack(side="left")
        self._cursor_label = tk.Label(logo_frame, text="▉", fg=C["green"], bg=C["bg_root"], font=("Courier New", 22, "bold"))
        self._cursor_label.pack(side="left")

        sub_frame = tk.Frame(bar, bg=C["bg_root"])
        sub_frame.grid(row=0, column=2, padx=(0, 18), sticky="e")
        tk.Label(sub_frame, text="CS4031  //  COMPILER CONSTRUCTION  //  16-OPCODE CPU SIMULATOR", fg=C["grey"], bg=C["bg_root"], font=("Courier New", 8)).pack(anchor="e")
        tk.Label(sub_frame, text=f"REGISTERS: {NUM_REGS}   MEM: 256B   ARCH: 8-BIT RETRO", fg=C["cyan_dim"], bg=C["bg_root"], font=("Courier New", 8)).pack(anchor="e")

    def _build_main(self):
        main = tk.Frame(self.root, bg=C["bg_root"])
        main.grid(row=1, column=0, sticky="nsew", padx=12, pady=(6, 0))
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=3)
        main.columnconfigure(2, weight=2)
        main.rowconfigure(0, weight=0)
        main.rowconfigure(1, weight=1)

        self._build_toolbar(main)
        self._build_editor_panel(main)
        self._build_asm_panel(main)
        self._build_runtime_panel(main)

    def _build_toolbar(self, parent):
        bar = tk.Frame(parent, bg=C["bg_root"], pady=6)
        bar.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 8))

        _crt_label(bar, text="LOAD PROGRAM:", fg=C["grey"], bg=C["bg_root"], font=FONT_UI_B).pack(side="left", padx=(0, 6))

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Retro.TCombobox", fieldbackground=C["bg_card"], background=C["bg_card"], foreground=C["cyan"], bordercolor=C["border"], arrowcolor=C["cyan"], font=FONT_UI_B)

        self.example_combo = ttk.Combobox(bar, textvariable=self.example_var, style="Retro.TCombobox", state="readonly", values=["Example 1", "Example 2", "Example 3", "Example 4"], width=16, font=FONT_UI_B)
        self.example_combo.pack(side="left", padx=(0, 4))
        self.example_combo.bind("<<ComboboxSelected>>", self._on_example_selected)

        btn_load = _make_crt_button(bar, "[ LOAD ]", self._load_from_file, accent=False)
        btn_load.configure(width=90)
        btn_load.pack(side="left", padx=(0, 6))

        btn_run = _make_crt_button(bar, "> COMPILE + RUN", self._compile_and_run, accent=True)
        btn_run.configure(width=180)
        btn_run.pack(side="left")

        _crt_label(bar, text=" SPEED:", fg=C["grey"], bg=C["bg_root"], font=FONT_UI_S).pack(side="left", padx=(10, 4))
        speed_box = ttk.Combobox(
            bar,
            state="readonly",
            values=["Slow (0.35s)", "Normal (0.20s)", "Fast (0.08s)", "Turbo (0.00s)"],
            width=15,
        )
        speed_box.current(1)
        speed_box.pack(side="left")
        speed_box.bind("<<ComboboxSelected>>", self._on_speed_changed)

        status_frame = tk.Frame(bar, bg=C["bg_root"])
        status_frame.pack(side="right", padx=(0, 4))
        _crt_label(status_frame, text="STATUS:", fg=C["grey"], bg=C["bg_root"], font=FONT_UI_S).pack(side="left", padx=(0, 4))
        _crt_label(status_frame, textvariable=self.step_var, fg=C["amber"], bg=C["bg_root"], font=FONT_UI_B).pack(side="left")

    def _panel(self, parent, col, title, subtitle, title_color=None):
        title_color = title_color or C["green"]
        outer = tk.Frame(parent, bg=C["bg_panel"], highlightbackground=C["border"], highlightthickness=1)
        outer.grid(row=1, column=col, sticky="nsew", padx=(0 if col == 0 else 6, 0))

        hdr = tk.Frame(outer, bg=C["bg_card"], height=36)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text=title, fg=title_color, bg=C["bg_card"], font=FONT_UI_B).pack(side="left", padx=(10, 0))
        tk.Label(hdr, text=subtitle, fg=C["grey"], bg=C["bg_card"], font=("Courier New", 8)).pack(side="right", padx=(0, 10))

        body = tk.Frame(outer, bg=C["bg_panel"])
        body.pack(fill="both", expand=True)
        return body

    def _build_editor_panel(self, parent):
        body = self._panel(parent, 0, " SOURCE CODE ", "RetroASM high-level source", title_color=C["green"])
        gutter_frame = tk.Frame(body, bg=C["bg_editor"])
        gutter_frame.pack(fill="both", expand=True)

        self.line_numbers = tk.Text(gutter_frame, width=4, wrap="none", bg=C["bg_editor"], fg=C["grey"], font=FONT_MONO_S, relief="flat", state="disabled", padx=4, pady=8, cursor="arrow")
        self.line_numbers.pack(side="left", fill="y")
        tk.Frame(gutter_frame, bg=C["border"], width=1).pack(side="left", fill="y")

        self.source_text = tk.Text(gutter_frame, wrap="none", bg=C["bg_editor"], fg=C["white"], insertbackground=C["green"], selectbackground=C["grey_mid"], selectforeground=C["white"], relief="flat", font=FONT_MONO, padx=10, pady=8, undo=True)
        self.source_text.pack(side="left", fill="both", expand=True)
        self.source_text.tag_configure("kw", foreground=C["cyan"])
        self.source_text.tag_configure("comment", foreground=C["grey"])
        self.source_text.tag_configure("number", foreground=C["amber"])
        self.source_text.tag_configure("funcname", foreground=C["green"])
        self.source_text.tag_configure("ident", foreground=C["white"])

        yscroll = tk.Scrollbar(gutter_frame, orient="vertical", command=self._sync_scroll, bg=C["bg_card"], troughcolor=C["bg_panel"], activebackground=C["green_dim"])
        yscroll.pack(side="right", fill="y")
        self.source_text.configure(yscrollcommand=yscroll.set)

        self.source_text.bind("<KeyRelease>", self._on_source_edit)

    def _sync_scroll(self, *args):
        self.source_text.yview(*args)
        self._update_line_numbers()

    def _update_line_numbers(self, event=None):
        self.line_numbers.configure(state="normal")
        self.line_numbers.delete("1.0", tk.END)
        count = int(self.source_text.index("end-1c").split(".")[0])
        self.line_numbers.insert("1.0", "\n".join(f"{i:>3}" for i in range(1, count + 1)))
        self.line_numbers.configure(state="disabled")
        self.line_numbers.yview_moveto(self.source_text.yview()[0])

    def _on_source_edit(self, event=None):
        self._update_line_numbers()
        self._highlight_source()

    def _highlight_source(self):
        src = self.source_text
        for tag in ("kw", "comment", "number", "funcname", "ident"):
            src.tag_remove(tag, "1.0", tk.END)

        content = src.get("1.0", tk.END)
        for m in re.finditer(r"//[^\n]*", content):
            src.tag_add("comment", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"\b(def|end|let|if|else|loop|while|out|in|halt|return)\b", content):
            src.tag_add("kw", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"\b\d+\b", content):
            src.tag_add("number", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"\bdef\s+([A-Za-z_]\w*)", content):
            src.tag_add("funcname", f"1.0+{m.start(1)}c", f"1.0+{m.end(1)}c")

    def _build_asm_panel(self, parent):
        body = self._panel(parent, 1, " COMPILED .RASM ", "Compiler output", title_color=C["green_dim"])
        self.asm_text = tk.Text(body, wrap="none", bg=C["bg_asm"], fg="#00cc66", insertbackground=C["white"], selectbackground=C["green_dark"], selectforeground=C["green"], relief="flat", font=FONT_MONO_S, padx=10, pady=8, state="disabled")
        self.asm_text.pack(side="left", fill="both", expand=True)
        yscroll = tk.Scrollbar(body, orient="vertical", command=self.asm_text.yview, bg=C["bg_card"], troughcolor=C["bg_panel"], activebackground=C["green_dim"])
        yscroll.pack(side="right", fill="y")
        self.asm_text.configure(yscrollcommand=yscroll.set)
        self.asm_text.tag_configure("opcode", foreground=C["cyan"])
        self.asm_text.tag_configure("label", foreground=C["amber"])
        self.asm_text.tag_configure("comment", foreground=C["grey"])
        self.asm_text.tag_configure("imm", foreground=C["green"])
        self.asm_text.tag_configure("reg", foreground=C["white"])
        self.asm_text.tag_configure("header", foreground=C["grey"])

    def _build_runtime_panel(self, parent):
        body = self._panel(parent, 2, " CPU REGISTERS ", "Live register state", title_color=C["amber"])

        flags_row = tk.Frame(body, bg=C["bg_panel"], pady=6)
        flags_row.pack(fill="x", padx=8)
        _crt_label(flags_row, text="FLAGS >", fg=C["grey"], bg=C["bg_panel"], font=FONT_UI_S).pack(side="left", padx=(0, 8))
        _crt_label(flags_row, textvariable=self.flags_var, fg=C["amber"], bg=C["bg_panel"], font=FONT_UI_B).pack(side="left")

        out_row = tk.Frame(body, bg=C["bg_panel"])
        out_row.pack(fill="x", padx=8, pady=(0, 8))
        _crt_label(out_row, textvariable=self.output_var, fg=C["green"], bg=C["bg_panel"], font=FONT_UI_B).pack(side="left")

        sym_hdr = tk.Frame(body, bg=C["bg_panel"])
        sym_hdr.pack(fill="x", padx=8, pady=(4, 2))
        _crt_label(sym_hdr, text="SYMBOL TABLE", fg=C["cyan"], bg=C["bg_panel"], font=FONT_UI_B).pack(side="left")

        self.symbol_text = tk.Text(
            body,
            height=8,
            wrap="word",
            bg=C["bg_editor"],
            fg=C["white"],
            font=FONT_MONO_S,
            relief="flat",
            padx=8,
            pady=6,
            state="disabled",
        )
        self.symbol_text.pack(fill="x", padx=8, pady=(0, 8))
        self.symbol_text.tag_configure("hdr", foreground=C["white"], font=("Courier New", 10, "bold"))
        self.symbol_text.tag_configure("keyword", foreground="#7fd8ff")
        self.symbol_text.tag_configure("identifier", foreground="#2f90ff")
        self.symbol_text.tag_configure("assign", foreground="#ff4466")
        self.symbol_text.tag_configure("number", foreground="#00ff66")
        self.symbol_text.tag_configure("operator", foreground="#d600ff")
        self.symbol_text.tag_configure("string", foreground="#c0c0c0")
        self.symbol_text.tag_configure("line", foreground=C["grey"])

        grid = tk.Frame(body, bg=C["bg_panel"])
        grid.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        for col in range(2):
            grid.columnconfigure(col, weight=1)

        for i in range(NUM_REGS):
            row_idx = i // 2
            col_idx = i % 2
            grid.rowconfigure(row_idx, weight=1)
            card = tk.Frame(grid, bg=C["bg_reg"], highlightbackground=C["border"], highlightthickness=1)
            card.grid(row=row_idx, column=col_idx, sticky="nsew", padx=4, pady=4)
            self.register_frames[f"R{i}"] = card

            inner = tk.Frame(card, bg=C["bg_reg"], padx=10, pady=6)
            inner.pack(fill="both", expand=True)
            tk.Label(inner, text=f"R{i}", fg=C["cyan"], bg=C["bg_reg"], font=("Courier New", 10, "bold"), anchor="w").pack(fill="x")
            value_label = tk.Label(inner, text="0x00", bg=C["bg_reg"], fg=C["white"], font=("Courier New", 15, "bold"), anchor="w")
            value_label.pack(fill="x", pady=(2, 0))
            dec_label = tk.Label(inner, text="(0)", bg=C["bg_reg"], fg=C["grey"], font=("Courier New", 8), anchor="w")
            dec_label.pack(fill="x")
            self.register_labels[f"R{i}"] = (value_label, dec_label)

    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=C["bg_card"], height=24)
        bar.grid(row=2, column=0, sticky="ew")
        tk.Label(bar, text="  RETROASM v1.0  |  OPCODES: 16  |  REGS: R0-R7  |  MEM: 256B", fg=C["grey"], bg=C["bg_card"], font=("Courier New", 8)).pack(side="left")

    def _on_example_selected(self, event=None):
        self._load_selected_example()

    def _load_selected_example(self):
        mapping = {"Example 1": EXAMPLE_1, "Example 2": EXAMPLE_2, "Example 3": EXAMPLE_3, "Example 4": EXAMPLE_4}
        self._load_example(mapping.get(self.example_var.get(), EXAMPLE_1))

    def _load_from_file(self):
        path = filedialog.askopenfilename(
            title="Load RetroASM Program",
            filetypes=[("RetroASM files", "*.retro"), ("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                src = f.read()
            self._load_example(src)
            self._set_status(f"LOADED FILE  //  {path}")
        except OSError as exc:
            messagebox.showerror("RetroASM Studio", f"Failed to load file:\n{exc}")

    def _on_speed_changed(self, event=None):
        widget = event.widget if event else None
        value = widget.get() if widget else ""
        speed_map = {
            "Slow (0.35s)": 0.35,
            "Normal (0.20s)": 0.20,
            "Fast (0.08s)": 0.08,
            "Turbo (0.00s)": 0.00,
        }
        self.speed_var.set(speed_map.get(value, 0.20))

    def _load_example(self, source):
        self.source_text.delete("1.0", tk.END)
        self.source_text.insert("1.0", source.strip() + "\n")
        self._update_line_numbers()
        self._highlight_source()
        self._set_asm_text("")
        self._set_status("READY  //  AWAITING COMPILE")
        self._update_registers({f"R{i}": 0 for i in range(NUM_REGS)}, {"eq": False, "lt": False, "gt": False}, [])

    def _set_status(self, text):
        self.step_var.set(text)

    def _set_asm_text(self, text):
        self.asm_text.configure(state="normal")
        self.asm_text.delete("1.0", tk.END)
        self.asm_text.insert("1.0", text)
        self._highlight_asm()
        self.asm_text.configure(state="disabled")

    def _set_symbol_table_text(self, text):
        self.symbol_text.configure(state="normal")
        self.symbol_text.delete("1.0", tk.END)
        self.symbol_text.insert("1.0", text)
        self._highlight_symbol_table()
        self.symbol_text.configure(state="disabled")

    def _highlight_asm(self):
        t = self.asm_text
        for tag in ("opcode", "label", "comment", "imm", "reg", "header"):
            t.tag_remove(tag, "1.0", tk.END)
        content = t.get("1.0", tk.END)
        for m in re.finditer(r"\b(LOAD|STORE|ADD|SUB|MUL|DIV|CMP|JMP|JEQ|JNE|JLT|JGT|JLE|JGE|CALL|RET|OUT|IN|HALT)\b", content):
            t.tag_add("opcode", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"^[A-Za-z_]\w*:", content, re.MULTILINE):
            t.tag_add("label", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r";[^\n]*", content):
            t.tag_add("comment", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"#\d+", content):
            t.tag_add("imm", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"\bR[0-7]\b", content):
            t.tag_add("reg", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"^;;[^\n]*", content, re.MULTILINE):
            t.tag_add("header", f"1.0+{m.start()}c", f"1.0+{m.end()}c")

    def _highlight_symbol_table(self):
        t = self.symbol_text
        for tag in ("hdr", "keyword", "identifier", "assign", "number", "operator", "string", "line"):
            t.tag_remove(tag, "1.0", tk.END)
        content = t.get("1.0", tk.END)
        for m in re.finditer(r"^#\s+TYPE\s+VALUE\s+LINE$", content, re.MULTILINE):
            t.tag_add("hdr", f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        type_colors = {
            "KEYWORD": "keyword",
            "IDENTIFIER": "identifier",
            "ASSIGN": "assign",
            "NUMBER": "number",
            "OPERATOR": "operator",
            "STRING": "string",
        }
        for type_name, tag in type_colors.items():
            for m in re.finditer(rf"\b{type_name}\b", content):
                t.tag_add(tag, f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        for m in re.finditer(r"\s\d+\s*$", content, re.MULTILINE):
            t.tag_add("line", f"1.0+{m.start()}c", f"1.0+{m.end()}c")

    def _update_registers(self, registers, flags, output):
        for reg, (val_lbl, dec_lbl) in self.register_labels.items():
            current = registers.get(reg, 0)
            previous = self.last_registers.get(reg, None)
            changed = previous is not None and previous != current
            val_lbl.configure(text=f"0x{current:02X}", fg=C["amber"] if changed else C["white"])
            dec_lbl.configure(text=f"({current})", fg=C["amber_dim"] if changed else C["grey"])
            card = self.register_frames.get(reg)
            if card:
                card.configure(highlightbackground=C["amber"] if changed else C["border"])
            self.last_registers[reg] = current

        eq = int(flags.get("eq", False))
        lt = int(flags.get("lt", False))
        gt = int(flags.get("gt", False))
        self.flags_var.set(f"EQ={eq}  LT={lt}  GT={gt}")
        self.output_var.set(f"OUTPUT > {output}")

    def _compile_and_run(self):
        if self.worker_thread and self.worker_thread.is_alive():
            messagebox.showinfo("RetroASM Studio", "Execution is already running.")
            return

        source = self.source_text.get("1.0", tk.END).strip()
        if not source:
            messagebox.showwarning("RetroASM Studio", "Please enter RetroASM source code.")
            return

        self._set_status("COMPILING...")
        self._set_asm_text("")
        self._update_registers({f"R{i}": 0 for i in range(NUM_REGS)}, {"eq": False, "lt": False, "gt": False}, [])

        def worker():
            try:
                lexer = Lexer(source)
                tokens = lexer.tokenize()
                parser = Parser(tokens)
                ast = parser.parse()
                analyzer = SemanticAnalyzer()
                analyzer.analyze(ast)
                instructions, rasm = compile_to_rasm(ast)
                self.root.after(0, lambda: self._set_asm_text(rasm))
                table_lines = ["#  TYPE        VALUE                     LINE"]
                for i, tok in enumerate(tokens):
                    if tok.type == "EOF":
                        continue
                    ttype = tok.type
                    if ttype in ("DEF", "END", "LET", "IF", "ELSE", "LOOP", "WHILE", "OUT", "IN", "HALT", "RETURN"):
                        cls = "KEYWORD"
                    elif ttype == "IDENT":
                        cls = "IDENTIFIER"
                    elif ttype == "NUMBER":
                        cls = "NUMBER"
                    elif ttype == "EQ":
                        cls = "ASSIGN"
                    elif ttype in ("PLUS", "MINUS", "STAR", "SLASH", "EQEQ", "NEQ", "LT", "GT", "LE", "GE"):
                        cls = "OPERATOR"
                    else:
                        cls = "STRING"
                    val = repr(tok.value)
                    table_lines.append(f"{i:<2} {cls:<11} {val:<25} {tok.line}")
                self.root.after(0, lambda: self._set_symbol_table_text("\n".join(table_lines)))
                self.cpu = CPU(instructions, verbose=False)
                self.root.after(0, lambda: self._set_status("RUNNING..."))

                def on_step(cpu, ins, pc):
                    snapshot = cpu.snapshot()

                    def apply_snapshot():
                        self._set_status(f"STEP {snapshot['step_count']:04d}  //  {ins.op}  //  PC={pc}")
                        self._update_registers(snapshot["registers"], snapshot["flags"], snapshot["output"])

                    self.root.after(0, apply_snapshot)

                output = self.cpu.run(step_callback=on_step, step_delay=float(self.speed_var.get()))

                def finished():
                    self._set_status(f"HALTED  //  OUTPUT: {output}")
                    final = self.cpu.snapshot() if self.cpu else {"registers": {}, "flags": {}, "output": []}
                    self._update_registers(final["registers"], final["flags"], final["output"])

                self.root.after(0, finished)

            except Exception as exc:
                self.root.after(0, lambda: messagebox.showerror("RetroASM Studio", str(exc)))
                self.root.after(0, lambda: self._set_status("ERROR  //  SEE DIALOG"))

        self.worker_thread = threading.Thread(target=worker, daemon=True)
        self.worker_thread.start()

    def run(self):
        self.root.mainloop()


EXAMPLE_1 = """
// RetroASM - Count down from 5 and accumulate sum (from proposal)
def main:
    let counter = 5
    let result  = 0

    loop while counter > 0:
        result  = result + counter
        counter = counter - 1
    end

    out result
    halt
end
"""

EXAMPLE_2 = """
// RetroASM - Fibonacci (first 8 terms summed)
def main:
    let a = 0
    let b = 1
    let sum = 0
    let i = 0

    loop while i < 8:
        sum = sum + a
        let tmp = a + b
        a = b
        b = tmp
        i = i + 1
    end

    out sum
    halt
end
"""

EXAMPLE_3 = """
// RetroASM - Function: square a number
def square(n):
    return n * n
end

def main:
    let x = 7
    let y = square(x)
    out y
    halt
end
"""

EXAMPLE_4 = """
// RetroASM - If/else: absolute difference
def main:
    let a = 3
    let b = 9
    let diff = 0

    if a > b:
        diff = a - b
    else:
        diff = b - a
    end

    out diff
    halt
end
"""


if __name__ == "__main__":
    RetroASMGUI().run()
