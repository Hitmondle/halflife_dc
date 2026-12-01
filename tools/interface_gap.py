#!/usr/bin/env python3
"""Which members of the GoldSrc mod-facing interfaces (SDK 2.x headers) the DC engine provides.

usage: interface_gap.py <hlsdk-portable clone> <branch> [--list]
Tables: server DLL_FUNCTIONS / NEW_DLL_FUNCTIONS (engine -> game), enginefuncs_t (game -> engine),
client cl_enginefunc_t + event/efx/tri/demo/net APIs (client -> engine), client exports (engine -> client).
DC side: the DC engine links game code statically, so a member counts as present when the DC tree has the
corresponding function (by the SDK's macro/function name or the DC PF_* mapping), not a table slot.
"""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
repo, branch = sys.argv[1], sys.argv[2]


def sdk(path):
    return subprocess.run(["git", "-C", repo, "show", "origin/%s:%s" % (branch, path)],
                          stdout=subprocess.PIPE).stdout.decode("latin-1")


def members(text, struct):
    text = re.sub(r"//[^\n]*|/\*.*?\*/", "", text, flags=re.S)
    m = re.search(r"\}\s*%s\s*;" % struct, text) or re.search(r"struct\s+%s\s*\{" % struct, text)
    if not m:
        return []
    if text[m.start()] == "}":
        end, depth, start = m.start(), 0, m.start()
        while start >= 0:
            depth += {"}": 1, "{": -1}.get(text[start], 0)
            if depth == 0:
                break
            start -= 1
    else:
        start = m.end() - 1
        depth, end = 0, start
        while end < len(text):
            depth += {"{": 1, "}": -1}.get(text[end], 0)
            if depth == 0:
                break
            end += 1
    return re.findall(r"\(\s*\*\s*(\w+)\s*\)", text[start:end])


dc = ""
for d in ("src/engine", "src/common", "src/client", "src/render", "src/halflife"):
    for f in os.listdir(os.path.join(ROOT, d)):
        if f.endswith((".c", ".cpp", ".h")):
            dc += open(os.path.join(ROOT, d, f), encoding="latin-1").read() + "\n"
dc_funcs = set(re.findall(r"^[\w\s\*]+?\b(\w+)\s*\([^;{]*\)\s*\{", dc, re.M))
dc_words = set(re.findall(r"\b\w+\b", dc))

TABLES = [
    ("engine->game  DLL_FUNCTIONS", "engine/eiface.h", "DLL_FUNCTIONS", lambda n: n[3:] if n.startswith("pfn") else n),
    ("engine->game  NEW_DLL_FUNCTIONS", "engine/eiface.h", "NEW_DLL_FUNCTIONS", lambda n: n[3:]),
    ("game->engine  enginefuncs_t", "engine/eiface.h", "enginefuncs_t", lambda n: n[3:]),
    ("client->engine cl_enginefunc_t", "engine/cdll_int.h", "cl_enginefunc_t", lambda n: n[3:] if n.startswith("pfn") else n),
    ("client->engine event_api", "common/event_api.h", "event_api_s", lambda n: n),
    ("client->engine efx_api", "common/r_efx.h", "efx_api_s", lambda n: n),
    ("client->engine tri_api", "common/triangleapi.h", "triangleapi_s", lambda n: n),
    ("client->engine demo_api", "common/demo_api.h", "demo_api_s", lambda n: n),
    ("client->engine net_api", "common/net_api.h", "net_api_s", lambda n: n),
]
listing = "--list" in sys.argv
print("%-34s %5s %5s" % ("interface", "SDK", "DC"))
for label, path, struct, short in TABLES:
    names = members(sdk(path), struct)
    have = [n for n in names if short(n) in dc_funcs or ("PF_" + short(n)) in dc_words or n in dc_words]
    print("%-34s %5d %5d" % (label, len(names), len(have)))
    if listing:
        print("    missing: " + " ".join(n for n in names if n not in have))
