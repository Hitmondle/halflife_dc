#!/usr/bin/env python3
"""Compare engine<->game boundary structs between the DC engine headers and a hlsdk-portable branch.
usage: abi_diff.py <hlsdk-portable clone> <branch>"""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
repo, branch = sys.argv[1], sys.argv[2]
STRUCTS = ["entvars_s", "globalvars_t", "edict_s", "TraceResult", "KeyValueData_s", "saverestore_s",
           "typedescription_s", "ENTITYTABLE", "levellist_s", "cvar_s", "link_s"]


def sdk(path):
    return subprocess.run(["git", "-C", repo, "show", "origin/%s:%s" % (branch, path)], stdout=subprocess.PIPE).stdout.decode("latin-1")


dc_text = ""
for d in ("src/engine", "src/common"):
    for f in os.listdir(os.path.join(ROOT, d)):
        if f.endswith(".h"):
            dc_text += open(os.path.join(ROOT, d, f), encoding="latin-1").read() + "\n"
sdk_text = "\n".join(sdk(p) for p in subprocess.run(["git", "-C", repo, "ls-tree", "-r", "--name-only", "origin/" + branch, "--", "engine", "common"],
                                                      stdout=subprocess.PIPE).stdout.decode().split() if p.endswith(".h"))


def fields(text, name):
    text = re.sub(r"//[^\n]*|/\*.*?\*/", "", text, flags=re.S)
    m = re.search(r"struct\s+%s\s*\{" % re.escape(name), text)
    if m:
        start = m.end() - 1
    else:
        m = re.search(r"\}\s*%s\s*;" % re.escape(name), text)  # typedef struct { ... } name;
        if not m:
            return None
        depth, start = 0, m.start()
        while start >= 0:
            depth += {"}": 1, "{": -1}.get(text[start], 0)
            if depth == 0:
                break
            start -= 1
    depth, end = 0, start
    while end < len(text):
        depth += {"{": 1, "}": -1}.get(text[end], 0)
        if depth == 0:
            break
        end += 1
    body = text[start + 1:end]
    return [" ".join(s.split()) for s in body.split(";") if s.strip()]


for s in STRUCTS:
    a, b = fields(dc_text, s), fields(sdk_text, s)
    if a is None or b is None:
        print("%-18s %s" % (s, "missing in " + ("DC" if a is None else "SDK")))
        continue
    if a == b:
        print("%-18s identical (%d fields)" % (s, len(a)))
        continue
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    print("%-18s DIFFERS: DC %d fields, SDK %d; first difference at %d: DC '%s' / SDK '%s'" %
          (s, len(a), len(b), i, a[i] if i < len(a) else "-", b[i] if i < len(b) else "-"))
