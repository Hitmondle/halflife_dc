#!/usr/bin/env python3
"""Half-Life DC build launcher: pick mods, set paths and options, build a disc, play it.

Runs tools/build_dc.py underneath, so the launcher and the command line always build the same thing.
Settings live in tools/launcher.local.json (git-ignored).
Add mods by dragging folders onto the window, with "Add mod...", or by double-clicking the mod list.
"""
import ctypes, json, os, queue, subprocess, sys, threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_dc  # noqa: E402  (classify_mod, read_liblist)

# Next to the tool, git-ignored. (Not %APPDATA%: packaged Python installs redirect it to a private folder.)
CONFIG = os.path.join(HERE, "launcher.local.json")

# Half-Life VGUI-ish palette: dark olive panels, amber text, orange highlight.
BG, PANEL, FIELD = "#1d1f1a", "#2b2e27", "#3a3d34"
TEXT, DIM, ORANGE = "#d9d3bd", "#8f8a74", "#ff9f1c"
OK, WARN, BAD = "#8fc96b", "#e6b84a", "#e0604a"
FONT = ("Trebuchet MS", 10)

PATHS = [  # key, label, kind, default, what it is for
    ("wce", "SH-4 compiler folder", "dir", r"E:\Microsoft eMbedded Tools\EVC\WCE300\BIN", "eMbedded Visual Tools 3.0 WCE300\\BIN (SHCL.EXE)"),
    ("linker", "Linker", "file", r"E:\Microsoft eMbedded Tools\EVC\WCE212\BIN\LINK.EXE", "LINK.EXE 6.01 from WCE212\\BIN"),
    ("vc6", "Visual C++ 6 folder", "dir", r"D:\Visual Studio 6", "provides mspdb60.dll"),
    ("proto", "Prototype disc (GDI)", "file", r"D:\ROMS\DC\Half-Life\Half-Life.GDI", "your May 15 2001 prototype; only read"),
    ("pc_valve", "PC Half-Life valve folder", "dir", r"D:\Half-Life\valve", "WADs/models that mods expect"),
    ("flycast", "Flycast emulator", "file", r"D:\Flycast\flycast.exe", "for Build & Play"),
    ("out", "Output folder", "dir", r"E:\hldc-gold-2001\work\launcher_out", "the finished GDI goes here"),
]
OPTIONS = [  # key, label, help
    ("fixes", "Apply bug fixes (HLDC_FIXES)", "Corrects defects the 2001 prototype shipped with. Off = exact original behaviour."),
    ("profile", "Performance overlay (HLDC_PROFILE)", "Frame times, load times and the last console lines on screen."),
]


def load_cfg():
    cfg = {"paths": {k: d for k, _, _, d, _ in PATHS}, "options": {"fixes": False, "profile": False}, "mods": []}
    try:
        with open(CONFIG) as f:
            saved = json.load(f)
        for k in cfg:
            if isinstance(cfg[k], dict):
                cfg[k].update(saved.get(k, {}))
            else:
                cfg[k] = saved.get(k, cfg[k])
    except (OSError, ValueError):
        pass
    return cfg


def save_cfg(cfg):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with open(CONFIG, "w") as f:
        json.dump(cfg, f, indent=1)


class DropTarget:
    """Accept folders dropped from Explorer (Win32 WM_DROPFILES; tkinter has no drag and drop)."""

    def __init__(self, widget, on_drop):
        if os.name != "nt":
            return
        u32, sh = ctypes.windll.user32, ctypes.windll.shell32
        self.hwnd = int(widget.wm_frame(), 16)
        proc_t = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t)
        u32.CallWindowProcW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
        u32.CallWindowProcW.restype = ctypes.c_ssize_t
        u32.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
        u32.SetWindowLongPtrW.restype = ctypes.c_void_p
        sh.DragQueryFileW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_uint]
        sh.DragFinish.argtypes = [ctypes.c_void_p]

        def wndproc(hwnd, msg, wp, lp):
            if msg == 0x0233:  # WM_DROPFILES
                n = sh.DragQueryFileW(wp, 0xFFFFFFFF, None, 0)
                paths = []
                for i in range(n):
                    buf = ctypes.create_unicode_buffer(1024)
                    sh.DragQueryFileW(wp, i, buf, 1024)
                    paths.append(buf.value)
                sh.DragFinish(wp)
                widget.after(0, on_drop, paths)
                return 0
            return u32.CallWindowProcW(self.old, hwnd, msg, wp, lp)

        self.proc = proc_t(wndproc)  # keep a reference or Windows calls freed memory
        self.old = u32.SetWindowLongPtrW(self.hwnd, -4, ctypes.cast(self.proc, ctypes.c_void_p))  # GWLP_WNDPROC
        sh.DragAcceptFiles(self.hwnd, True)


class Launcher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = load_cfg()
        self.proc = None
        self.lines = queue.Queue()
        self.title("Half-Life DC - Build Launcher")
        self.configure(bg=BG)
        self.minsize(860, 600)
        self.geometry("980x680")
        self._style()
        self._header()
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        nb.add(self._mods_tab(nb), text="  MODS  ")
        nb.add(self._options_tab(nb), text="  GAME  ")
        nb.add(self._paths_tab(nb), text="  TOOLS  ")
        nb.add(self._log_tab(nb), text="  BUILD LOG  ")
        self.nb = nb
        self._footer()
        self.refresh_mods()
        self.check_paths()
        self.drop = DropTarget(self, self.add_mods)
        self.after(100, self._pump)
        self.protocol("WM_DELETE_WINDOW", self._close)

    # ---- look -----------------------------------------------------------------
    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=TEXT, fieldbackground=FIELD, font=FONT, bordercolor=PANEL)
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", background=PANEL, foreground=DIM, padding=(10, 6), font=(FONT[0], 10, "bold"))
        s.map("TNotebook.Tab", background=[("selected", FIELD)], foreground=[("selected", ORANGE)])
        s.configure("TFrame", background=BG)
        s.configure("Panel.TFrame", background=PANEL)
        s.configure("TLabel", background=BG, foreground=TEXT)
        s.configure("Dim.TLabel", background=BG, foreground=DIM, font=(FONT[0], 9))
        s.configure("PanelDim.TLabel", background=PANEL, foreground=DIM, font=(FONT[0], 9))
        s.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
        s.configure("TButton", background=FIELD, foreground=TEXT, padding=(12, 6), borderwidth=1)
        s.map("TButton", background=[("active", "#4a4e42"), ("disabled", PANEL)], foreground=[("disabled", DIM)])
        s.configure("Go.TButton", background="#5a3d10", foreground=ORANGE, font=(FONT[0], 11, "bold"), padding=(18, 8))
        s.map("Go.TButton", background=[("active", "#7a5214"), ("disabled", PANEL)])
        s.configure("TCheckbutton", background=BG, foreground=TEXT)
        s.map("TCheckbutton", background=[("active", BG)])
        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=26, borderwidth=0)
        s.configure("Treeview.Heading", background=FIELD, foreground=ORANGE, font=(FONT[0], 9, "bold"), relief="flat")
        s.map("Treeview", background=[("selected", "#5a3d10")], foreground=[("selected", ORANGE)])
        s.configure("TEntry", foreground=TEXT, insertcolor=TEXT)
        s.configure("Horizontal.TProgressbar", background=ORANGE, troughcolor=PANEL, bordercolor=PANEL)

    def _header(self):
        h = tk.Frame(self, bg=BG)
        h.pack(fill="x", padx=14, pady=(12, 6))
        tk.Label(h, text="HALF-LIFE", bg=BG, fg=ORANGE, font=("Trebuchet MS", 22, "bold")).pack(side="left")
        tk.Label(h, text="  DREAMCAST  /  BUILD LAUNCHER", bg=BG, fg=DIM, font=("Trebuchet MS", 12)).pack(side="left", pady=(8, 0))

    def _footer(self):
        f = tk.Frame(self, bg=BG)
        f.pack(fill="x", padx=14, pady=(0, 12))
        self.status = ttk.Label(f, text="Ready.", style="Dim.TLabel")
        self.status.pack(side="left")
        self.bar = ttk.Progressbar(f, mode="indeterminate", length=160)  # shown only while building
        self.play_btn = ttk.Button(f, text="BUILD & PLAY", style="Go.TButton", command=lambda: self.build(play=True))
        self.play_btn.pack(side="right")
        self.build_btn = ttk.Button(f, text="BUILD DISC", command=self.build)
        self.build_btn.pack(side="right", padx=8)
        self.stop_btn = ttk.Button(f, text="Stop", command=self.stop, state="disabled")
        self.stop_btn.pack(side="right")

    # ---- mods -----------------------------------------------------------------
    def _mods_tab(self, nb):
        t = ttk.Frame(nb, style="TFrame")
        ttk.Label(t, text="Drag mod folders here from Explorer, or use Add mod. Leave empty to build the plain game.",
                  style="Dim.TLabel").pack(anchor="w", pady=(10, 6))
        cols = ("name", "folder", "kind", "status")
        tv = ttk.Treeview(t, columns=cols, show="headings", selectmode="extended")
        for c, w, label in (("name", 230, "GAME"), ("folder", 110, "FOLDER"), ("kind", 90, "TYPE"), ("status", 70, "STATUS")):
            tv.heading(c, text=label)
            tv.column(c, width=w, anchor="w", stretch=(c == "name"))
        tv.tag_configure("ok", foreground=OK)
        tv.tag_configure("warn", foreground=WARN)
        tv.tag_configure("error", foreground=BAD)
        tv.pack(fill="both", expand=True)
        tv.bind("<<TreeviewSelect>>", lambda e: self.show_note())
        tv.bind("<Double-1>", lambda e: self.pick_mod() if not tv.identify_row(e.y) else self.open_mod())
        tv.bind("<Delete>", lambda e: self.remove_mod())
        self.tv = tv
        self.note = ttk.Label(t, text="", style="Dim.TLabel", wraplength=900, justify="left")
        self.note.pack(anchor="w", pady=6)
        b = ttk.Frame(t)
        b.pack(fill="x")
        ttk.Button(b, text="Add mod...", command=self.pick_mod).pack(side="left")
        ttk.Button(b, text="Remove", command=self.remove_mod).pack(side="left", padx=6)
        ttk.Button(b, text="Open folder", command=self.open_mod).pack(side="left")
        self.size_lbl = ttk.Label(b, text="", style="Dim.TLabel")
        self.size_lbl.pack(side="right")
        return t

    def add_mods(self, paths):
        added = []
        for p in paths:
            p = os.path.abspath(p)
            if os.path.isfile(p) and os.path.basename(p).lower() == "liblist.gam":
                p = os.path.dirname(p)
            if not os.path.isdir(p):
                continue
            if p.lower() in (m.lower() for m in self.cfg["mods"]):
                continue
            kind, status, note = build_dc.classify_mod(p)
            if kind == "unknown":
                messagebox.showwarning("Not a mod", "%s\n\n%s" % (p, note))
                continue
            self.cfg["mods"].append(p)
            added.append(os.path.basename(p))
        if added:
            save_cfg(self.cfg)
            self.refresh_mods()
            self.status.config(text="Added: " + ", ".join(added))

    def pick_mod(self):
        p = filedialog.askdirectory(title="Choose a mod folder (the one with liblist.gam)",
                                    initialdir=os.path.dirname(self.cfg["paths"]["pc_valve"]))
        if p:
            self.add_mods([p])

    def remove_mod(self):
        sel = set(self.tv.selection())
        self.cfg["mods"] = [m for i, m in enumerate(self.cfg["mods"]) if str(i) not in sel]
        save_cfg(self.cfg)
        self.refresh_mods()

    def open_mod(self):
        for i in self.tv.selection():
            os.startfile(self.cfg["mods"][int(i)])

    def refresh_mods(self):
        self.tv.delete(*self.tv.get_children())
        self.notes = {}
        code = 0
        for i, path in enumerate(self.cfg["mods"]):
            kind, status, note = build_dc.classify_mod(path) if os.path.isdir(path) else ("missing", "error", "folder not found")
            lib = build_dc.read_liblist(path) if os.path.isdir(path) else {}
            code += kind == "source"
            label = {"ok": "OK", "warn": "PARTIAL", "error": "NO"}[status]
            self.tv.insert("", "end", iid=str(i), tags=(status,),
                           values=(lib.get("game", os.path.basename(path)).strip(), os.path.basename(path), kind, label))
            self.notes[str(i)] = "%s\n%s" % (path, note)
        est, _ = build_dc.estimate_disc_bytes(self.cfg["mods"])
        over = bool(self.cfg["mods"]) and est > build_dc.GD_HD_BYTES
        if code > 1:
            self.note.config(text="Only one mod with its own game code can be on a disc. Remove the others.", foreground=BAD)
        elif over:
            self.note.config(text="Estimated disc data (~%.0f MB) exceeds one GD-ROM (%.0f MB). Drop a mod before building."
                             % (est / 1e6, build_dc.GD_HD_BYTES / 1e6), foreground=BAD)
        else:
            self.note.config(text="", foreground=DIM)
        if self.cfg["mods"]:
            self.size_lbl.config(text="%d mod(s)  |  ~%.0f / %.0f MB" % (len(self.cfg["mods"]), est / 1e6, build_dc.GD_HD_BYTES / 1e6),
                                 foreground=BAD if over else DIM)
        else:
            self.size_lbl.config(text="0 mod(s)", foreground=DIM)

    def show_note(self):
        sel = self.tv.selection()
        self.note.config(text=self.notes.get(sel[0], "") if sel else "", foreground=DIM)

    # ---- options and paths ------------------------------------------------------
    def _options_tab(self, nb):
        t = ttk.Frame(nb)
        ttk.Label(t, text="Game build options", font=(FONT[0], 12, "bold"), foreground=ORANGE).pack(anchor="w", pady=(12, 8))
        self.opt_vars = {}
        for key, label, help_ in OPTIONS:
            v = tk.BooleanVar(value=self.cfg["options"].get(key, False))
            v.trace_add("write", lambda *a, k=key, v=v: self._set_opt(k, v.get()))
            ttk.Checkbutton(t, text=label, variable=v).pack(anchor="w", pady=(6, 0))
            ttk.Label(t, text=help_, style="Dim.TLabel").pack(anchor="w", padx=24)
            self.opt_vars[key] = v
        ttk.Label(t, text="\nWith no mods and both options off you get the faithful Gold 2001 build.\n"
                          "Mods are added on the MODS tab; a disc with mods gets a Mods entry on the Dreamcast main menu.",
                  style="Dim.TLabel", justify="left").pack(anchor="w")
        return t

    def _set_opt(self, k, v):
        self.cfg["options"][k] = v
        save_cfg(self.cfg)

    def _paths_tab(self, nb):
        t = ttk.Frame(nb)
        ttk.Label(t, text="Tools and files", font=(FONT[0], 12, "bold"), foreground=ORANGE).grid(row=0, column=0, sticky="w", pady=(12, 8))
        self.path_vars, self.path_marks = {}, {}
        for r, (key, label, kind, _, help_) in enumerate(PATHS, start=1):
            ttk.Label(t, text=label).grid(row=2 * r - 1, column=0, sticky="w", padx=(0, 10), pady=(6, 0))
            v = tk.StringVar(value=self.cfg["paths"].get(key, ""))
            v.trace_add("write", lambda *a, k=key, v=v: self._set_path(k, v.get()))
            ttk.Entry(t, textvariable=v, width=70).grid(row=2 * r - 1, column=1, sticky="we", pady=(6, 0))
            ttk.Button(t, text="Browse", command=lambda k=key, kd=kind, v=v: self._browse(kd, v)).grid(row=2 * r - 1, column=2, padx=6, pady=(6, 0))
            mark = ttk.Label(t, text="", width=10)
            mark.grid(row=2 * r - 1, column=3, sticky="w", pady=(6, 0))
            ttk.Label(t, text=help_, style="Dim.TLabel").grid(row=2 * r, column=1, sticky="w")
            self.path_vars[key], self.path_marks[key] = v, mark
        t.columnconfigure(1, weight=1)
        return t

    def _browse(self, kind, var):
        p = filedialog.askdirectory(initialdir=var.get()) if kind == "dir" else \
            filedialog.askopenfilename(initialdir=os.path.dirname(var.get()) or None)
        if p:
            var.set(os.path.normpath(p))

    def _set_path(self, k, v):
        self.cfg["paths"][k] = v
        save_cfg(self.cfg)
        self.check_paths()

    def check_paths(self):
        problems = []
        for key, label, kind, _, _ in PATHS:
            p = self.cfg["paths"].get(key, "")
            if key == "wce":
                ok = os.path.isfile(os.path.join(p, "SHCL.EXE"))
            elif key == "vc6":
                ok = os.path.isfile(os.path.join(p, "Common", "MSDev98", "Bin", "MSPDB60.DLL"))
            elif key == "out":
                ok = bool(p)
            else:
                ok = os.path.isdir(p) if kind == "dir" else os.path.isfile(p)
            if hasattr(self, "path_marks"):
                self.path_marks[key].config(text="found" if ok else "MISSING", foreground=OK if ok else BAD)
            if not ok and key not in ("flycast", "pc_valve"):
                problems.append(label)
        self.path_problems = problems
        return problems

    # ---- build ------------------------------------------------------------------
    def _log_tab(self, nb):
        t = ttk.Frame(nb)
        self.log = tk.Text(t, bg="#121310", fg=TEXT, insertbackground=TEXT, font=("Consolas", 9), relief="flat",
                           wrap="none", state="disabled")
        self.log.tag_configure("err", foreground=BAD)
        self.log.tag_configure("warn", foreground=WARN)
        self.log.tag_configure("good", foreground=OK)
        sb = ttk.Scrollbar(t, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(fill="both", expand=True, pady=(8, 0))
        return t

    def build(self, play=False):
        if self.proc:
            return
        if self.check_paths():
            messagebox.showerror("Missing tools", "Fix these on the TOOLS tab first:\n\n" + "\n".join(self.path_problems))
            return
        if self.cfg["mods"]:
            est, per_mod = build_dc.estimate_disc_bytes(self.cfg["mods"])
            if est > build_dc.GD_HD_BYTES:
                lines = "\n".join("  %-10s %5.0f MB" % (n, sz / 1e6) for n, sz in per_mod)
                messagebox.showerror("Too much data for one GD-ROM",
                                     "Estimated disc data is ~%.0f MB of %.0f MB max (before PC valve files):\n\n%s\n\nDrop a mod and try again."
                                     % (est / 1e6, build_dc.GD_HD_BYTES / 1e6, lines))
                return
        p, o = self.cfg["paths"], self.cfg["options"]
        tag = build_dc.mod_set_tag([os.path.basename(m.rstrip("\\/")).upper() for m in self.cfg["mods"]]) or "GOLD"
        out = os.path.join(p["out"], tag + ("_PROF" if o.get("profile") else "") + ("_FIX" if o.get("fixes") else ""))
        cmd = [sys.executable, "-I", os.path.join(HERE, "build_dc.py"), "--wce", p["wce"], "--linker", p["linker"],
               "--vc6", p["vc6"], "--proto", p["proto"], "--pc-valve", p["pc_valve"], "--gdi", out,
               "--out", "../obj/L_" + os.path.basename(out)]
        for m in self.cfg["mods"]:
            cmd += ["--mod", m]
        if o.get("profile"):
            cmd += ["--define", "HLDC_PROFILE=1"]
        if o.get("fixes"):
            cmd += ["--define", "HLDC_FIXES=1"]
        if play:
            cmd.append("--run")
        env = dict(os.environ, HLDC_FLYCAST=p["flycast"])
        self._log_clear()
        self._log("> " + subprocess.list2cmdline(cmd) + "\n")
        self.nb.select(3)
        self.proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        threading.Thread(target=self._reader, args=(self.proc,), daemon=True).start()
        self._busy(True, "Building%s..." % (" and launching" if play else ""))

    def _reader(self, proc):
        for raw in proc.stdout:
            self.lines.put(raw.decode("latin-1"))
        self.lines.put(("done", proc.wait()))

    def _pump(self):
        try:
            while True:
                item = self.lines.get_nowait()
                if isinstance(item, tuple):
                    rc = item[1]
                    self.proc = None
                    self._busy(False, "Done. Disc ready." if rc == 0 else "Build failed (see log).")
                    self._log(("\nFinished OK\n", "good") if rc == 0 else ("\nFAILED (exit %d)\n" % rc, "err"))
                else:
                    tag = "err" if ("error" in item.lower() or "failed" in item.lower()) else \
                        "warn" if "warning" in item.lower() else "good" if item.startswith("GDI:") else None
                    self._log((item, tag))
        except queue.Empty:
            pass
        self.after(80, self._pump)

    def stop(self):
        if self.proc:
            self.proc.kill()

    def _busy(self, on, text):
        self.status.config(text=text)
        for b in (self.build_btn, self.play_btn):
            b.config(state="disabled" if on else "normal")
        self.stop_btn.config(state="normal" if on else "disabled")
        if on:
            self.bar.pack(side="left", padx=12)
            self.bar.start(12)
        else:
            self.bar.stop()
            self.bar.pack_forget()

    def _log(self, item):
        text, tag = item if isinstance(item, tuple) else (item, None)
        self.log.config(state="normal")
        self.log.insert("end", text, tag or ())
        self.log.see("end")
        self.log.config(state="disabled")

    def _log_clear(self):
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")

    def _close(self):
        if self.proc and not messagebox.askyesno("Build running", "A build is running. Stop it and quit?"):
            return
        self.stop()
        self.destroy()


if __name__ == "__main__":
    if os.name == "nt":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # crisp text on high-DPI screens
        except (AttributeError, OSError):
            pass
    Launcher().mainloop()
