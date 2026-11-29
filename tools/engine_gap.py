#!/usr/bin/env python3
"""Inventory what a hlsdk-portable branch's server code needs from the engine that the DC engine lacks.

usage: engine_gap.py <hlsdk-portable clone> <branch>
Reports: engine macros used (and whether the DC enginecallback.h maps them), entvars_t fields used that the
DC progdefs.h lacks, and client events the code plays back (the DC engine has no event system).
"""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
repo, branch = sys.argv[1], sys.argv[2]


def git(*a):
    return subprocess.run(["git", "-C", repo] + list(a), stdout=subprocess.PIPE, check=True).stdout.decode("latin-1")


files = [f for f in git("ls-tree", "-r", "--name-only", "origin/" + branch, "--", "dlls").split() if f.endswith((".cpp", ".h"))]
code = {f: git("show", "origin/%s:%s" % (branch, f)) for f in files}
allcode = "\n".join(code.values())

sdk_cb = git("show", "origin/%s:dlls/enginecallback.h" % branch)
sdk_macros = dict(re.findall(r"#define\s+(\w+)\s+\(?\*?g_engfuncs\.(pfn\w+)", sdk_cb))
dc_cb = open(os.path.join(ROOT, "src", "halflife", "enginecallback.h"), encoding="latin-1").read()
dc_macros = set(re.findall(r"#define\s+(\w+)\b", dc_cb))
used = sorted(m for m in sdk_macros if re.search(r"\b%s\b" % m, "\n".join(v for k, v in code.items() if not k.endswith("enginecallback.h"))))
direct = sorted(set(re.findall(r"g_engfuncs\.(pfn\w+)", "\n".join(v for k, v in code.items() if not k.endswith("enginecallback.h")))))
missing = [m for m in used if m not in dc_macros]
print("engine macros used: %d, missing in DC enginecallback.h: %d" % (len(used), len(missing)))
for m in missing:
    n = len(re.findall(r"\b%s\b" % m, allcode))
    print("   %-28s -> %-26s %4d uses" % (m, sdk_macros[m], n))
print("direct g_engfuncs.pfn* uses: %d %s" % (len(direct), " ".join(direct)))

dc_pd = open(os.path.join(ROOT, "src", "engine", "progdefs.h"), encoding="latin-1").read()
dc_ent = dc_pd[dc_pd.index("typedef struct entvars_s"):]
dc_fields = set(re.findall(r"\b(\w+)\s*(?:\[\d+\])?\s*;", dc_ent[:dc_ent.index("} entvars_t")]))
sdk_pd = git("show", "origin/%s:engine/progdefs.h" % branch)
sdk_ent = sdk_pd[sdk_pd.index("typedef struct entvars_s"):]
sdk_fields = re.findall(r"^\s*[\w\s\*]+?\b(\w+)\s*(?:\[\d+\])?\s*;", sdk_ent[:sdk_ent.index("} entvars_t")], re.M)
extra = [f for f in sdk_fields if f not in dc_fields]
used_extra = [f for f in extra if re.search(r"(pev|->v|\bv)\s*(->|\.)\s*%s\b" % f, allcode)]
print("entvars_t fields SDK2 has, DC lacks: %d; used by this code: %d: %s" % (len(extra), len(used_extra), " ".join(used_extra)))

events = sorted(set(re.findall(r'PRECACHE_EVENT\s*\(\s*1\s*,\s*"([^"]+)"', allcode)))
print("client events precached: %d: %s" % (len(events), " ".join(os.path.basename(e) for e in events)))
