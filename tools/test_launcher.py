#!/usr/bin/env python3
"""Smoke test: drive the launcher's real Build path (no clicks) and check a GDI comes out.
usage: python -I tools/test_launcher.py <mod folder> [...]"""
import importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("launcher", os.path.join(HERE, "launcher.pyw"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)

L.save_cfg = lambda cfg: None          # never touch the user's saved settings
app = L.Launcher()
app.cfg["mods"] = [os.path.abspath(m) for m in sys.argv[1:]]
app.refresh_mods()
result = {}


def poll():
    if app.proc is None and app.status.cget("text") != "Ready.":
        result["status"] = app.status.cget("text")
        result["log"] = app.log.get("1.0", "end")
        app.destroy()
    else:
        app.after(500, poll)


app.after(300, app.build)
app.after(1000, poll)
app.mainloop()
gdi = [l for l in result.get("log", "").splitlines() if l.startswith("GDI: ")]
print(result.get("status"))
print(gdi[0] if gdi else "\n".join(result.get("log", "").splitlines()[-15:]))
assert result.get("status", "").startswith("Done") and gdi and os.path.exists(gdi[0][5:]), "launcher build failed"
print("launcher smoke test passed")
