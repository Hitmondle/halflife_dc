#!/usr/bin/env python3
"""Command-line build of projects/halflife_dc.dsw without the VC6 IDE.

Reads each .dsp's settings for the chosen configuration (ADD CPP / LIB32 / LINK32, per-file
ADD/SUBTRACT CPP, Exclude_From_Build), expands the WCE platform macros the IDE would supply and
calls the Windows CE Toolkit SH-4 compiler (shcl.exe) and linker directly.

usage: build_dc.py [--config Release|Debug] [--wce <dir with SHCL.EXE>] [--vc6 <VC6 root>]
                   [--define NAME=VAL ...] [--out <dir>] [--clean]
Environment overrides: HLDC_WCE_BIN, HLDC_VC6.
Full compiler output goes to <out>/build.log; only errors and warnings are echoed.
"""
import argparse, glob, hashlib, json, os, re, shlex, shutil, struct, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sky_pvr  # noqa: E402
import studio_split  # noqa: E402
import lt2_grid  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
ORDER = ["zlib", "client", "halflife", "halflife_dc"]  # dependency order from halflife_dc.dsw

MACROS = {
    "CEVersion": "211",
    "CEConfigName": "DRAGON",
    "CESubsystem": "windowsce,2.12",  # original HALFLIFE_DC.EXE header says subsystem 2.12
    "CENoDefaultLib": "libc.lib",
}


def expand(s):
    return re.sub(r"\$\((\w+)\)", lambda m: MACROS.get(m.group(1), m.group(0)), s)


def parse_dsp(name, cfg):
    want = '"$(CFG)" == "%s - Win32 (WCE SH4) %s"' % (name, cfg)
    lines = open(os.path.join(PROJ, name + ".dsp"), encoding="latin-1").read().splitlines()
    p = {"cpp": "", "lib": None, "link": None, "outdir": None, "intdir": None, "files": []}
    active = True       # inside the wanted !IF branch (or outside any branch)
    cur = None          # current source file dict
    for l in lines:
        s = l.strip()
        if s.startswith("!IF") or s.startswith("!ELSEIF"):
            active = want in s
            continue
        if s == "!ENDIF":
            active = True
            continue
        if s.startswith("SOURCE="):
            path = s[7:].strip('"')
            cur = {"path": path, "add": [], "sub": [], "exclude": False}
            continue
        if s == "# End Source File":
            if cur and not cur["exclude"] and re.search(r"\.(c|cpp)$", cur["path"], re.I):
                p["files"].append(cur)
            cur = None
            continue
        if not active:
            continue
        if cur is not None:
            if s.startswith("# ADD CPP"):
                cur["add"].append(s[9:].strip())
            elif s.startswith("# SUBTRACT CPP"):
                cur["sub"].append(s[14:].strip())
            elif s.startswith("# PROP Exclude_From_Build 1"):
                cur["exclude"] = True
            continue
        if s.startswith("# ADD CPP"):
            p["cpp"] = s[9:].strip()
        elif s.startswith("# ADD LIB32"):
            p["lib"] = s[11:].strip()
        elif s.startswith("# ADD LINK32"):
            p["link"] = s[12:].strip()
        elif s.startswith('# PROP Output_Dir'):
            p["outdir"] = s.split('"')[1]
        elif s.startswith('# PROP Intermediate_Dir'):
            p["intdir"] = s.split('"')[1]
    return p


def split(s):
    """Tokenise a .dsp option string; drop the IDE's quotes (subprocess re-quotes as needed)."""
    out = []
    for t in shlex.split(expand(s), posix=False):
        if len(t) >= 2 and t[0] == '"' and t[-1] == '"':
            t = t[1:-1]
        t = re.sub(r'^(/\w+:?)"(.*)"$', r"\1\2", t)  # /libpath:"x" and /FI"x"
        out.append(t)
    return out


def flags_for(base, f, defines):
    toks = split(base)
    toks = [t for t in toks if t not in ("/YX", "/c")]  # no auto-PCH; /c added explicitly
    for a in f["add"]:
        toks += split(a)
    for sub in f["sub"]:
        for t in split(sub):
            if t in toks:
                toks.remove(t)
    for d in defines:
        toks += ["/D", d]
    return toks


INCLUDE_RE = re.compile(r'^\s*#\s*include\s+"([^"]+)"', re.M)
_dep_cache = {}


def include_dirs(toks, env):
    """Directories quoted #includes resolve against: /I flags, then the repo's INCLUDE entries."""
    dirs = [os.path.normpath(os.path.join(PROJ, toks[i + 1])) for i, t in enumerate(toks[:-1]) if t == "/I"]
    dirs += [d for d in env.get("INCLUDE", "").split(os.pathsep) if d.startswith(ROOT)]
    forced = [os.path.normpath(t[3:]) for t in toks if t.startswith("/FI")]
    return tuple(dirs), tuple(forced)


def newest_dep(src, dirs_forced):
    """Latest mtime of a source and everything it #includes (quoted includes, recursively). Without this a
    changed header, or a .c file included into another (hldc_events.c into host.c), would not rebuild."""
    dirs, forced = dirs_forced
    seen, newest = set(), 0.0
    stack = [src] + list(forced)
    while stack:
        path = stack.pop()
        if path in seen or not os.path.exists(path):
            continue
        seen.add(path)
        newest = max(newest, os.path.getmtime(path))
        if path not in _dep_cache:
            names = INCLUDE_RE.findall(open(path, encoding="latin-1").read())
            _dep_cache[path] = names
        here = os.path.dirname(path)
        for name in _dep_cache[path]:
            for d in (here,) + dirs:
                cand = os.path.normpath(os.path.join(d, name))
                if os.path.exists(cand):
                    stack.append(cand)
                    break
    return newest


def run(cmd, cwd, log, env):
    log.write("\n> " + subprocess.list2cmdline(cmd) + "\n")
    r = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = r.stdout.decode("latin-1")
    log.write(out)
    log.flush()
    for line in out.splitlines():
        if re.search(r"\b(error|fatal error|warning) [A-Z]*\d+", line) and "warning" not in line.lower():
            print(line)
    return r.returncode, out


def mod_set_tag(names, limit=40):
    """Deterministic directory tag for an ordered mod list; appends a short SHA-1 when truncated."""
    joined = "_".join(names)
    if len(joined) <= limit:
        return joined
    digest = hashlib.sha1("\n".join(names).encode("utf-8")).hexdigest()[:8]
    return joined[:limit - 9].rstrip("_") + "_" + digest


def validate_toolchain(shcl, link, dumpbin, proto, need_dumpbin, need_proto):
    missing = []
    if not os.path.isfile(shcl):
        missing.append("SHCL.EXE: " + shcl)
    if not os.path.isfile(link):
        missing.append("LINK.EXE: " + link)
    if need_dumpbin and not os.path.isfile(dumpbin):
        missing.append("DUMPBIN.EXE: " + dumpbin)
    if need_proto and not os.path.isfile(proto):
        missing.append("prototype GDI: " + proto)
    if missing:
        sys.exit("missing required build tool(s):\n  " + "\n  ".join(missing))


def build_fingerprint(a, mod, shcl, link):
    return json.dumps({
        "config": a.config,
        "defines": sorted(a.define),
        "mods": [[m["name"], m["code"], m["data"]] for m in (mod["mods"] if mod else [])],
        "full": bool(mod and mod["full"]),
        "shcl": os.path.abspath(shcl),
        "linker": os.path.abspath(link),
    }, sort_keys=True)


def sync_fingerprint(objroot, fp, clean):
    """Force a clean rebuild if objroot holds artifacts from a different build configuration."""
    fp_path = os.path.join(objroot, ".build_fingerprint")
    prev = None
    if os.path.isfile(fp_path):
        with open(fp_path, encoding="utf-8") as f:
            prev = f.read()
    has_artifacts = any(f.lower().endswith((".lib", ".exe")) for f in os.listdir(objroot)) or any(
        os.path.isdir(os.path.join(objroot, d)) and any(x.lower().endswith(".obj") for x in os.listdir(os.path.join(objroot, d)))
        for d in os.listdir(objroot)
    )
    if not clean and has_artifacts and prev != fp:
        print("build config changed (or unrecorded): forcing clean rebuild of %s" % objroot)
        clean = True
    if clean:
        for f in os.listdir(objroot):
            if f.lower().endswith((".lib", ".exe")):
                os.remove(os.path.join(objroot, f))
    with open(fp_path, "w", encoding="utf-8") as f:
        f.write(fp)
    return clean


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="Release")
    ap.add_argument("--wce", default=os.environ.get("HLDC_WCE_BIN", r"E:\Microsoft eMbedded Tools\EVC\WCE300\BIN"))
    ap.add_argument("--vc6", default=os.environ.get("HLDC_VC6", r"D:\Visual Studio 6"))
    ap.add_argument("--define", action="append", default=[])
    ap.add_argument("--out", default=None, help="override obj root (default: dsp Output_Dir)")
    ap.add_argument("--linker", default=os.environ.get("HLDC_LINK", r"E:\Microsoft eMbedded Tools\EVC\WCE212\BIN\LINK.EXE"),
                    help="linker 6.01 (WCE212) matches the original EXE and emits no .edata")
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--ice-fallback", action="store_true",
                    help="recompile files that crash the 8281 back-end with /Od (non-faithful, testing only)")
    ap.add_argument("--mod", action="append", default=[],
                    help="mod folder; repeatable. Source mod (dlls/, cl_dlls/, data/) or a PC mod folder (liblist.gam)")
    ap.add_argument("--pc-valve", default=os.environ.get("HLDC_PC_VALVE", r"D:\Half-Life\valve"),
                    help="PC Half-Life valve folder, for WADs that mod maps expect")
    ap.add_argument("--gdi", help="also master a GDI into this folder (needs HLDC_PROTO_GDI or --proto)")
    ap.add_argument("--proto", default=os.environ.get("HLDC_PROTO_GDI", r"D:\ROMS\DC\Half-Life\Half-Life.GDI"))
    ap.add_argument("--run", action="store_true", help="boot the mastered GDI in Flycast (HLDC_FLYCAST)")
    a = ap.parse_args()
    fallback = []
    mod = setup_mods(a) if a.mod else None

    env = dict(os.environ)
    env["PATH"] = os.pathsep.join([a.wce, os.path.join(a.vc6, r"Common\MSDev98\Bin"),
                                   os.path.join(a.vc6, r"VC98\Bin"), env.get("PATH", "")])
    env["INCLUDE"] = os.pathsep.join(([mod["gen"]] if mod else []) +
                                     [os.path.join(ROOT, "wcesdk211", "inc"), os.path.join(ROOT, "dx6sdk", "include")])
    env["LIB"] = os.pathsep.join([os.path.join(ROOT, "wcesdk211", "lib", "retail"), os.path.join(ROOT, "dx6sdk", "lib")])
    shcl = os.path.join(a.wce, "SHCL.EXE")
    link = a.linker or os.path.join(a.wce, "LINK.EXE")
    dumpbin = os.path.join(a.vc6, "VC98", "Bin", "DUMPBIN.EXE")
    validate_toolchain(shcl, link, dumpbin, a.proto, bool(mod and mod["full"]), bool(a.gdi))
    if a.gdi and mod:
        est, _ = estimate_disc_bytes(a.mod)
        if est > GD_HD_BYTES:
            sys.exit("disc data estimate: %.0f MB of %.0f MB (before PC valve files) - too much data for one GD-ROM: drop a mod" % (est / 1e6, GD_HD_BYTES / 1e6))
    if mod and mod["full"]:
        probe_layout(mod["gen"], env, shcl)
        write_engfuncs(mod["gen"], mod["full"])
        mod["sr"] = write_save_exports(mod["gen"], mod["full"], a.define, a.config)

    first = parse_dsp("halflife_dc", a.config)
    objroot = os.path.normpath(os.path.join(PROJ, a.out or (mod and mod["out"]) or first["outdir"]))
    os.makedirs(objroot, exist_ok=True)
    clean = sync_fingerprint(objroot, build_fingerprint(a, mod, shcl, link), a.clean)
    t0 = time.time()
    errors = 0
    with open(os.path.join(objroot, "build.log"), "w") as log:
        for name in ORDER:
            if name == "halflife_dc" and mod and mod["full"]:
                filter_entities_by_lib(mod["gen"], os.path.join(objroot, "halflife.lib"), dumpbin, env)
            p = parse_dsp(name, a.config)
            if mod:
                if name == "halflife" and mod["full"]:
                    full_server_project(p, mod["full"], mod["gen"], mod.get("sr"))
                else:
                    trees = {k: v for k, v in mod["trees"].items() if not (name == "halflife_dc" and mod["full"] and k == "halflife")}
                    add_mod_sources(p, name, trees, mod["overlays"])
                p["files"] += [{"path": f, "add": [], "sub": [], "exclude": False} for f in mod["extra"].get(name, [])]
            outdir = objroot
            intdir = os.path.join(objroot, os.path.basename(p["intdir"]))
            os.makedirs(intdir, exist_ok=True)
            objs = []
            # group files with identical flags into one compiler invocation
            groups = {}
            for f in p["files"]:
                toks = flags_for(p["cpp"], f, a.define)
                src = os.path.normpath(os.path.join(PROJ, f["path"]))
                obj = os.path.join(intdir, os.path.splitext(os.path.basename(src))[0] + ".obj")
                objs.append(obj)
                if clean or not os.path.exists(obj) or os.path.getmtime(obj) < newest_dep(src, include_dirs(toks, env)):
                    groups.setdefault(tuple(toks), []).append(src)
            for toks, srcs in groups.items():
                for s in srcs:  # a failed compile must not leave an older .obj behind to be linked
                    stale = os.path.join(intdir, os.path.splitext(os.path.basename(s))[0] + ".obj")
                    if os.path.exists(stale):
                        os.remove(stale)
                cmd = [shcl] + list(toks) + ["/c", "/Fo" + intdir + "\\", "/Fd" + os.path.join(intdir, name + ".pdb")] + srcs
                rc, out = run(cmd, PROJ, log, env)
                ice = [s for s in srcs if re.search(r"[\\/]" + re.escape(os.path.basename(s)) + r"\(\d+\) : error CBE6051", out, re.I)]
                if ice and a.ice_fallback:
                    # Toolkit 12.00.8281 back-end crashes on some functions at any optimisation level.
                    # Recompile only those files unoptimised; this is NOT a faithful baseline.
                    ladder = [("-Qfast", [t for t in toks if t != "/Qfast"]),
                              ("/Od", ["/Od" if t in ("/O2", "/O1", "/Ox") else t for t in toks if not t.startswith("/Ob")]),
                              ("/Od -Qfast", ["/Od" if t in ("/O2", "/O1", "/Ox") else t for t in toks
                                              if not t.startswith("/Ob") and t != "/Qfast"])]
                    for s in ice:
                        for label, t2 in ladder:
                            rc2, _ = run([shcl] + t2 + ["/c", "/Fo" + intdir + "\\", "/Fd" + os.path.join(intdir, name + ".pdb"), s], PROJ, log, env)
                            if rc2 == 0:
                                break
                        fallback.append((name, os.path.relpath(s, ROOT), label, rc2))
                        print("ICE fallback %s: %s (rc=%d)" % (label, os.path.relpath(s, ROOT), rc2))
                # compile failures surface below as missing objects (fallback may have recovered them)
            artifact = os.path.join(outdir, name + (".lib" if p["link"] is None else ".exe"))
            missing = [o for o in objs if not os.path.exists(o)]
            if missing:
                if os.path.exists(artifact):
                    os.remove(artifact)
                print("%s: %d objects missing (first: %s)" % (name, len(missing), missing[0]))
                errors += 1
                if p["link"] is None:
                    print("stopping build: prerequisite library %s failed" % name)
                    break
                continue
            rsp = os.path.join(intdir, name + ".rsp")
            if p["link"] is None:  # static library
                open(rsp, "w").write("\n".join('"%s"' % o for o in objs))
                rc, _ = run([link, "-lib"] + split(p["lib"] or "")
                            + ["/out:" + artifact, "@" + rsp], PROJ, log, env)
            else:
                ltoks = split(p["link"])
                ltoks = [("/libpath:" + outdir) if t.lower().startswith("/libpath:") else t for t in ltoks]
                open(rsp, "w").write("\n".join('"%s"' % o for o in objs))
                rc, _ = run([link] + ltoks + ["/out:" + artifact,
                                              "/pdb:" + os.path.join(outdir, name + ".pdb"),
                                              "/map:" + os.path.join(outdir, name + ".map"), "@" + rsp], PROJ, log, env)
            if rc:
                if os.path.exists(artifact):
                    os.remove(artifact)
                errors += 1
            print("%-12s %3d files, %3d compiled, rc=%d" % (name, len(objs), sum(len(v) for v in groups.values()), rc))
            if rc and p["link"] is None:
                print("stopping build: prerequisite library %s failed" % name)
                break
    for name, path, label, rc in fallback:
        print("WARNING non-faithful object: %s/%s built with %s (rc=%d)" % (name, path, label, rc))
    print("done in %.0fs, %d failing step(s); log: %s" % (time.time() - t0, errors, os.path.join(objroot, "build.log")))
    if errors:
        sys.exit(1)
    if a.gdi:
        gdi = master_gdi(a, os.path.join(objroot, "halflife_dc.exe"), mod)
        if a.run:
            flycast = os.environ.get("HLDC_FLYCAST", r"D:\Flycast\flycast.exe")
            subprocess.Popen([flycast, gdi], cwd=os.path.dirname(flycast))


# ---------------------------------------------------------------------------
# Mods. Two kinds, any number of either, at most one with game code:
#  - source mod:  dlls/*.cpp (server), cl_dlls/*.cpp (client), data/ (disc files).
#    Its code is linked into this EXE (a file named like an SDK file replaces it)
#    and the EXE starts with -game <NAME>.
#  - PC mod folder (has liblist.gam): its content goes on the disc as /<NAME>/ and
#    the in-game Mods page starts it. Binaries (dlls, exes) are never copied.
# ---------------------------------------------------------------------------
MOD_SRC_DIRS = {"halflife": "dlls", "client": "cl_dlls"}
SKIP_DIRS = {"dlls", "cl_dlls", "save", "logs", "bin", "addons", "podbot", "media"}
SKIP_EXT = {".dll", ".exe", ".so", ".dylib", ".pdb", ".lib", ".bat", ".log", ".avi", ".mp4", ".bik", ".dem"}
GD_HD_BYTES = (549150 - 45000) * 2048   # GD-ROM high-density area
GD_BASE_BYTES = 488940705               # prototype ISO contents (docs/status.md)
SKY_PVR_BYTES = 18432                   # conservative lower bound for converted 256x256 VQ sky .pvr


def estimate_mod_bytes(root):
    """Fast lower-bound estimate of bytes a mod folder adds to the GD-ROM (before PC valve dependencies)."""
    if not root or not os.path.isdir(root):
        return 0
    kind, _, _ = classify_mod(root)
    if kind == "source":
        data_root = os.path.join(root, "data")
        if not os.path.isdir(data_root):
            return 0
        skip_dirs = False
    elif kind == "content":
        data_root = root
        skip_dirs = True
    else:
        return 0
    total = 0
    for dirpath, dirs, files in os.walk(data_root):
        rel = os.path.relpath(dirpath, data_root).replace("\\", "/").lower()
        if skip_dirs:
            dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS]
        for fn in files:
            if os.path.splitext(fn)[1].lower() in SKIP_EXT:
                continue
            if rel == "gfx/env" and fn.lower().endswith(".tga"):
                total += SKY_PVR_BYTES
            else:
                try:
                    total += os.path.getsize(os.path.join(dirpath, fn))
                except OSError:
                    pass
    return total


def estimate_disc_bytes(mod_paths):
    """Return (estimated_total_bytes, [(MOD_NAME, mod_bytes), ...]) for a mod selection."""
    by_name = {}
    for p in mod_paths:
        if not p or not os.path.isdir(p):
            continue
        name = os.path.basename(os.path.abspath(p).rstrip("\\/")).upper()
        sz = estimate_mod_bytes(p)
        if name not in by_name or sz > by_name[name]:
            by_name[name] = sz
    items = list(by_name.items())
    return GD_BASE_BYTES + sum(sz for _, sz in items), items

# What each requested mod needs from the game code (lower-case folder name).
# "hl" = runs on the stock Half-Life game code; "port:<branch>" = custom game code with an
# open-source reimplementation in FWGS hlsdk-portable, not yet ported to the Dreamcast build;
# "closed" = custom game code with no compatibly licensed source.
MOD_CODE = {
    "darkstar": "hl", "uplink": "hl", "valve": "hl",
    "gearbox": "port:opfor", "opfor": "port:opfor", "hunger": "port:theyhunger", "theyhunger": "port:theyhunger",
    "poke646": "port:poke646", "aom": "port:aom", "aomdc": "port:aomdc", "asheep": "port:asheep",
    "azuresheep": "port:asheep", "dmc": "port:dmc",
    "ricochet": "closed", "tfc": "closed", "cstrike": "closed",
}


def read_liblist(root):
    info = {}
    p = os.path.join(root, "liblist.gam")
    if os.path.exists(p):
        for line in open(p, encoding="latin-1"):
            m = re.match(r'\s*(\w+)\s+"([^"]*)"', line)
            if m:
                info.setdefault(m.group(1).lower(), m.group(2))
    return info


def classify_mod(root):
    """(kind, status, note) for a mod folder. Used by the build and the launcher."""
    root = os.path.abspath(root)
    key = os.path.basename(root.rstrip("\\/")).lower()
    lib = read_liblist(root)
    if any(os.path.isdir(os.path.join(root, d)) and any(f.lower().endswith((".c", ".cpp")) for f in os.listdir(os.path.join(root, d)))
           for d in MOD_SRC_DIRS.values()):
        return "source", "ok", "game code built from source"
    if not lib:
        return "unknown", "error", "no liblist.gam and no dlls/*.cpp: not a mod folder"
    mp = lib.get("type", "").lower().startswith("multiplayer")
    code = MOD_CODE.get(key)
    if code is None:
        gd = lib.get("gamedll", "").lower().replace("/", "\\")
        code = "hl" if "valve\\dlls\\hl.dll" in gd else "unknown"
    if code == "hl":
        return "content", "ok" if not mp else "warn", "runs on Half-Life game code" + (" (multiplayer-only mod)" if mp else "")
    if code.startswith("port:"):
        return "content", "warn", ("custom game code: open-source port 'hlsdk-portable/%s' exists, not yet ported to DC; "
                                   "maps load, custom weapons/monsters missing" % code[5:])
    if code == "closed":
        return "content", "error", "closed-source game code, no compatible source: maps load but the game will not play correctly"
    return "content", "warn", "unknown game DLL '%s': content only, custom code missing" % lib.get("gamedll", "?")


def mod_name(root):
    name = os.path.basename(os.path.abspath(root).rstrip("\\/")).upper()
    if not re.match(r"^[A-Z0-9_]{1,8}$", name):
        sys.exit("mod folder name must be 1-8 chars A-Z 0-9 _ (ISO9660 directory): " + name)
    if name in ("VALVE", "BARNEY"):
        sys.exit("mod folder may not reuse a campaign directory name: " + name)
    return name


SRC_TREES = {"halflife": ("src/halflife", "dlls"), "client": ("src/client", "cl_dlls")}


def source_port_for(name):
    """mods/<name> in this repo when it carries game code (e.g. a port made by port_hlsdk_mod.py)."""
    d = os.path.join(ROOT, "mods", name.lower())
    return d if os.path.isdir(d) and classify_mod(d)[0] == "source" else None


def setup_mods(a):
    by_name = {}
    for path in a.mod:
        root = os.path.abspath(path)
        kind, status, note = classify_mod(root)
        if kind == "unknown":
            sys.exit("%s: %s" % (path, note))
        name = mod_name(root)
        m = by_name.setdefault(name, {"name": name, "code": None, "data": None, "lib": {}, "note": note})
        if kind == "source":
            m["code"] = root
            if os.path.isdir(os.path.join(root, "data")) and not m["data"]:
                m["data"], m["lib"] = os.path.join(root, "data"), read_liblist(os.path.join(root, "data"))
        else:
            m["data"], m["lib"], m["note"] = root, read_liblist(root), note
            if not m["code"] and source_port_for(name):
                m["code"] = source_port_for(name)
                m["note"] = "game code from " + os.path.relpath(m["code"], ROOT)
    mods = list(by_name.values())
    for m in mods:
        m["kind"] = "source" if m["code"] else "content"
        print("mod %-8s %-7s %s" % (m["name"], m["kind"], m["note"]))
    code = [m for m in mods if m["code"]]
    if len(code) > 1:
        sys.exit("only one mod with game code per EXE (static link): " + ", ".join(m["name"] for m in code))
    out = "../obj/Mod_" + mod_set_tag([m["name"] for m in mods])
    gen = os.path.normpath(os.path.join(PROJ, out, "gen"))
    os.makedirs(gen, exist_ok=True)
    trees, overlays, mod_files = {}, {}, []
    if code:
        # Compile the game projects from a merged tree (SDK files + the mod's files on top), so every
        # #include "x.h" sees the mod's version, also from SDK files the mod did not touch.
        for proj, (src, sub) in SRC_TREES.items():
            tree = os.path.join(gen, proj)
            if os.path.isdir(tree):
                shutil.rmtree(tree)
            shutil.copytree(os.path.join(ROOT, src), tree)
            overlay = os.path.join(code[0]["code"], sub)
            overlays[proj] = set()
            if os.path.isdir(overlay):
                for f in os.listdir(overlay):
                    overlays[proj].add(f.lower())
                    shutil.copy2(os.path.join(overlay, f), os.path.join(tree, f))
                    if proj == "halflife" and f.lower().endswith((".c", ".cpp")):
                        mod_files.append(os.path.join(tree, f))
            for f in os.listdir(tree):  # newer mod code includes SDK headers along more paths
                if f.lower().endswith(".h"):
                    add_pragma_once(os.path.join(tree, f))
            trees[proj] = tree
        a.define.append('HLDC_MOD_DIR="%s"' % code[0]["name"])
    full = code and os.path.isdir(os.path.join(code[0]["code"], "server", "dlls")) and os.path.join(code[0]["code"], "server")
    if full:
        a.define.append("HLDC_FULLGAME=1")
        mod_files = [os.path.join(d, f) for d, _, fs in os.walk(os.path.join(full, "dlls")) for f in fs if f.endswith(".cpp")]
    write_mod_tables(gen, mod_files, full_table=bool(full))
    write_mod_menu(gen, mods)
    extra = {}
    client_dir = trees.get("client", os.path.join(ROOT, "src", "client"))
    # look for a definition of EV_HookEvents, not the declaration in cdll_int.cpp
    if not any(re.search(r"^void\s+EV_HookEvents\s*\([^)]*\)\s*(\{|$)", open(os.path.join(client_dir, f), encoding="latin-1").read(), re.M)
               for f in os.listdir(client_dir) if f.lower().endswith((".c", ".cpp"))):
        default = os.path.join(gen, "hldc_ev_default.cpp")
        with open(default, "w") as f:
            f.write("// Generated: this mod's client code registers no GoldSrc events.\nvoid EV_HookEvents( void ) {}\n")
        extra["client"] = [default]
    a.define.append("HLDC_MODS=1")
    return {"mods": mods, "gen": gen, "out": out, "trees": trees, "overlays": overlays, "extra": extra, "full": full}


# ---------------------------------------------------------------------------
# Full SDK 2.x server (mods/<name>/server, from port_hlsdk_mod.py --full) on the glue in tools/hlsdk_dc.
# ---------------------------------------------------------------------------
GLUE = os.path.join(ROOT, "tools", "hlsdk_dc")


def probe_layout(gen, env, shcl):
    """dc_layout.h: the SH-4 compiler's own sizes/offsets of the engine<->game types (mod-build defines)."""
    asm = os.path.join(gen, "probe.asm")
    inc = []
    for d in ("engine", "common", "render", "util", "util/zlib", "network", "audio", "halflife"):
        inc += ["/I", os.path.join(ROOT, "src", *d.split("/"))]
    r = subprocess.run([shcl, "/nologo", "/c", "/Qsh4r7", "/D_WIN32_WCE=211", "/DDRAGON", "/DSHx", "/DSH4", "/D_SH4_",
                        "/DUNDER_CE=211", "/DUNICODE", "/D_UNICODE", "/DGLQUAKE", "/DHLDC_MODS=1"] + inc +
                       ["/Fa" + asm, "/Fo" + os.path.join(gen, "probe.obj"), os.path.join(GLUE, "dc_layout_probe.c")],
                       env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit("layout probe failed:\n" + r.stdout.decode("latin-1")[-1500:])
    lines, values = open(asm, encoding="latin-1").read().splitlines(), {}
    for i, l in enumerate(lines):
        m = re.match(r"\s*_probe_(\w+):", l)
        if m:
            v = next(re.search(r"\.data\.l\s+(\d+)", x).group(1) for x in lines[i:i + 4] if re.search(r"\.data\.l\s+\d+", x))
            values[m.group(1)] = int(v)
    with open(os.path.join(gen, "dc_layout.h"), "w") as f:
        f.write("/* generated by build_dc.py from dc_layout_probe.c (SH-4 compiler, HLDC_MODS=1) */\n")
        f.writelines("#define DC_%s %d\n" % (k.upper(), v) for k, v in sorted(values.items()))
    return values


def write_engfuncs(gen, server):
    """hldc_engaddr.c: one address per enginefuncs_t slot, in SDK order, mapped to the DC engine's functions
    through the two enginecallback.h files; slots without a DC function get a stub that stops with its name."""
    eiface = re.sub(r"//[^\n]*|/\*.*?\*/", "", open(os.path.join(server, "engine", "eiface.h"), encoding="latin-1").read(), flags=re.S)
    body = eiface[eiface.index("typedef struct enginefuncs_s"):]
    body = body[body.index("{") + 1:body.index("} enginefuncs_t")]
    # one slot per member declaration: its first (*name); parameters that are themselves function pointers
    # (pfnAddServerCommand's callback, pfnDeltaAddEncoder's conditionalencode) are not slots
    slots = [re.search(r"\(\s*\*\s*(\w+)\s*\)", d).group(1) for d in body.split(";") if re.search(r"\(\s*\*\s*\w+\s*\)", d)]
    sdk_cb = open(os.path.join(server, "dlls", "enginecallback.h"), encoding="latin-1").read()
    dc_cb = open(os.path.join(ROOT, "src", "halflife", "enginecallback.h"), encoding="latin-1").read()
    by_macro = dict(re.findall(r"#define\s+(\w+)\s+\(\*g_engfuncs\.(\w+)\)", sdk_cb))
    dc_macro = dict(re.findall(r"^#define\s+(\w+)\s+([A-Za-z_]\w*)\s*$", dc_cb, re.M))
    dc_names = set(re.findall(r"^\s*extern\s+[\w\s\*]+?\b(\w+)\s*\(", open(os.path.join(ROOT, "src", "halflife", "eng_builtins.h"), encoding="latin-1").read(), re.M))
    mapping = {pfn: dc_macro[m] for m, pfn in by_macro.items() if m in dc_macro}
    for pfn in slots:  # members SDK code calls directly: PF_<X>, PF_<X>_I or <X>
        base = pfn[3:] if pfn.startswith("pfn") else pfn
        for cand in ("PF_" + base, "PF_" + base + "_I", base):
            if pfn not in mapping and cand in dc_names:
                mapping[pfn] = cand
    mapping.update({"pfnPrecacheEvent": "PF_precache_event_I", "pfnPlaybackEvent": "PF_playback_event_I",
                    "pfnFunctionFromName": "FunctionFromName", "pfnNameForFunction": "NameForFunction",
                    "pfnGetPlayerAuthId": "HLDC_GetPlayerAuthId",
                    "pfnGetPhysicsKeyValue": "HLDC_GetPhysicsKeyValue", "pfnSetPhysicsKeyValue": "HLDC_SetPhysicsKeyValue",
                    "pfnGetPhysicsInfoString": "HLDC_GetPhysicsInfoString",
                    "pfnEntitiesInPVS": "PVSFindEntities", "pfnEndSection": "Host_EndSection",
                    "pfnInfo_RemoveKey": "Info_RemoveKey", "pfnCvar_DirectSet": "HLDC_Cvar_DirectSet",
                    "pfnSetGroupMask": "PF_SetGroupMask", "pfnAddServerCommand": "PF_AddServerCommand",
                    "CheckParm": "PF_CheckParm", "pfnGetFileSize": "PF_GetFileSize",
                    "pfnSetFatPVS": "PF_SetFatPVS", "pfnSetFatPAS": "PF_SetFatPAS",
                    "pfnCheckVisibility": "PF_CheckVisibility",
                    "pfnVoice_GetClientListening": "HLDC_Voice_GetClientListening",
                    "pfnVoice_SetClientListening": "HLDC_Voice_SetClientListening"})
    out = ["/* generated by build_dc.py: g_engfuncs for SDK 2.x game code on the Dreamcast engine */",
           "void Sys_Error( char *error, ... );", "extern char gGlobalVariables;",
           "void *gpGlobals = &gGlobalVariables;\t/* the C name the DC engine sets/reads */",
           "/* single player listen server: the local player's ID, as WON GoldSrc reports it */",
           "static const char *HLDC_GetPlayerAuthId( void *e ) { return \"VALVE_ID_LOOPBACK\"; }",
           "/* the Dreamcast has no voice chat: nobody hears anybody */",
           "static int HLDC_Voice_GetClientListening( int r, int s ) { return 0; }",
           "static int HLDC_Voice_SetClientListening( int r, int s, int l ) { return 0; }",
           "void HLDC_GetPhysicsKeyValue( void ); void HLDC_SetPhysicsKeyValue( void ); void HLDC_GetPhysicsInfoString( void ); void HLDC_Cvar_DirectSet( void );\t/* hldc_glue_crt.c */"]
    out += ["void %s( void );" % f for f in sorted(set(mapping.values())) if not f.startswith("HLDC_")]
    missing = [s for s in slots if s not in mapping]
    out += ["static void HLDC_Missing_%s( void ) { Sys_Error( \"Engine function %s is not implemented on the Dreamcast\\n\" ); }" % (s, s) for s in missing]
    out.append("int hldc_engaddr_count = %d;" % len(slots))
    out.append("void *hldc_engaddr[%d] = {" % len(slots))
    out += ["\t(void *)%s,\t/* %s */" % (mapping.get(s, "HLDC_Missing_" + s), s) for s in slots]
    out.append("};")
    with open(os.path.join(gen, "hldc_engaddr.c"), "w") as f:
        f.write("\n".join(out) + "\n")
    with open(os.path.join(gen, "hldc_engfuncs.cpp"), "w") as f:
        f.write('#include "extdll.h"\nextern "C" { extern int hldc_engaddr_count; extern void *hldc_engaddr[]; void Sys_Error( char *, ... ); }\n'
                "void HLDC_FillEngfuncs( enginefuncs_t *t )\n{\n"
                "\tif ( sizeof( *t ) != hldc_engaddr_count * sizeof( void * ) )\n"
                "\t\tSys_Error( \"enginefuncs_t has %d bytes, address table %d slots\\n\", (int)sizeof( *t ), hldc_engaddr_count );\n"
                "\tmemcpy( t, hldc_engaddr, sizeof( *t ) );\n}\n")
    has_new = any("GetNewDLLFunctions" in open(os.path.join(d, f), encoding="latin-1").read()
                  for d, _, fs in os.walk(os.path.join(server, "dlls")) for f in fs if f.endswith(".cpp"))
    with open(os.path.join(gen, "dc_layout.h"), "a") as f:
        f.write("#define HLDC_HAS_NEW_DLL_FUNCTIONS %d\n" % has_new)
    print("engine table: %d slots, %d mapped to the DC engine, %d stop with their name if called" % (len(slots), len(slots) - len(missing), len(missing)))


FULL_CLIENT_ONLY = {"mpstubb.cpp"}  # the SDK's client-build stubs of server classes
_SR_FALSE_MACROS = {"_DEBUG", "DEBUG", "PATH_SPARKLE_DEBUG", "CLIENT_DLL", "OEM_BUILD", "HLDEMO_BUILD"}


def _strip_cpp_preserve_offsets(text):
    """Blank comments and string/char literal bodies with spaces, keeping exact 1:1 char offsets and newlines."""
    out = []
    i, n = 0, len(text)
    while i < n:
        two = text[i:i + 2]
        if two == "//":
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif two == "/*":
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\r\n]", " ", text[i:j]))
            i = j
        elif text[i] in ('"', "'"):
            q = text[i]
            j = i + 1
            while j < n and text[j] != q:
                j += 2 if text[j] == "\\" and j + 1 < n else 1
            end = min(j + 1, n)
            out.append(q + re.sub(r"[^\r\n]", " ", text[i + 1:max(i + 1, end - 1)]) + (q if end > i + 1 else ""))
            i = end
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def _eval_pp_expr(expr, defined, explicit_zero):
    """Evaluate a simple #if/#elif expression for release/debug SDK server builds."""
    s = expr.strip()
    if not s:
        return True
    toks = re.findall(r"defined\s*\(\s*\w+\s*\)|defined\s+\w+|&&|\|\||[()!]|==|!=|\w+", s)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def parse_or():
        val = parse_and()
        while peek() == "||":
            pos[0] += 1
            rhs = parse_and()
            val = val or rhs
        return val

    def parse_and():
        val = parse_eq()
        while peek() == "&&":
            pos[0] += 1
            rhs = parse_eq()
            val = val and rhs
        return val

    def parse_eq():
        val = parse_unary()
        while peek() in ("==", "!="):
            op = toks[pos[0]]
            pos[0] += 1
            rhs = parse_unary()
            val = (val == rhs) if op == "==" else (val != rhs)
        return val

    def parse_unary():
        if peek() == "!":
            pos[0] += 1
            return not parse_unary()
        if peek() == "(":
            pos[0] += 1
            val = parse_or()
            if peek() == ")":
                pos[0] += 1
            return val
        tok = peek()
        if tok is None:
            return True
        pos[0] += 1
        m = re.match(r"defined\s*\(?\s*(\w+)\s*\)?$", tok)
        if m:
            return m.group(1) in defined
        if tok.isdigit():
            return int(tok) != 0
        if tok in explicit_zero:
            return False
        if tok in defined:
            return True
        if tok in _SR_FALSE_MACROS:
            return False
        return True

    return bool(parse_or())


def _strip_disabled_pp_preserve_offsets(text, defined, explicit_zero):
    """Blank disabled #if/#ifdef/#ifndef branches while preserving exact 1:1 char offsets and newlines."""
    out = []
    # Each stack frame: [parent_active, branch_taken, cur_active]
    stack = [[True, True, True]]
    for line in text.splitlines(keepends=True):
        s = line.lstrip()
        nl = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
        body_len = len(line) - len(nl)
        if re.match(r"#\s*if\b", s):
            parent = stack[-1][2]
            cond = parent and _eval_pp_expr(re.sub(r"^#\s*if\b", "", s), defined, explicit_zero)
            stack.append([parent, cond, cond])
            out.append(" " * body_len + nl)
        elif re.match(r"#\s*ifdef\b", s):
            m = re.match(r"#\s*ifdef\s+(\w+)", s)
            parent = stack[-1][2]
            name = m.group(1) if m else ""
            cond = parent and (name in defined or (name not in _SR_FALSE_MACROS and name not in explicit_zero and name.endswith("_H")))
            stack.append([parent, cond, cond])
            out.append(" " * body_len + nl)
        elif re.match(r"#\s*ifndef\b", s):
            m = re.match(r"#\s*ifndef\s+(\w+)", s)
            parent = stack[-1][2]
            name = m.group(1) if m else ""
            cond = parent and (name not in defined)
            stack.append([parent, cond, cond])
            out.append(" " * body_len + nl)
        elif re.match(r"#\s*elif\b", s):
            if len(stack) > 1:
                parent, taken, _ = stack[-1]
                cond = parent and (not taken) and _eval_pp_expr(re.sub(r"^#\s*elif\b", "", s), defined, explicit_zero)
                stack[-1] = [parent, taken or cond, cond]
            out.append(" " * body_len + nl)
        elif re.match(r"#\s*else\b", s):
            if len(stack) > 1:
                parent, taken, _ = stack[-1]
                cond = parent and (not taken)
                stack[-1] = [parent, True, cond]
            out.append(" " * body_len + nl)
        elif re.match(r"#\s*endif\b", s):
            if len(stack) > 1:
                stack.pop()
            out.append(" " * body_len + nl)
        else:
            out.append(line if stack[-1][2] else (" " * body_len + nl))
    return "".join(out)


def _write_if_changed(path, text):
    data = text.encode("latin-1")
    if os.path.isfile(path):
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return True


def _rewrite_parent_includes(text, orig_dir):
    """Rewrite #include \"../...\" to resolved absolute paths so staged copies under gen/sr/ resolve identically."""
    def repl(m):
        inc = m.group(2)
        if ".." not in inc:
            return m.group(0)
        resolved = os.path.normpath(os.path.join(orig_dir, inc))
        if os.path.isfile(resolved):
            return '%s"%s"' % (m.group(1), resolved.replace("\\", "/"))
        return m.group(0)
    return re.sub(r'(^\s*#\s*include\s+)"([^"]+)"', repl, text, flags=re.M)


def write_save_exports(gen, server, defines=(), config="Release"):
    """Generate HLDC_RegisterAllExports() and per-TU HLDC_SR_* registrars for an SDK 2.x server tree.

    Writes staged copies of only the modified headers/home .cpp files under gen/sr/ (leaving mods/ untouched).
    Covers every defined EXPORT member function and every SetThink/SetTouch/SetUse/SetBlocked/SetMoveDone target.
    """
    dlls_root = os.path.join(server, "dlls")
    defined = set()
    explicit_zero = set()
    if config.lower() == "debug":
        defined |= {"_DEBUG", "DEBUG"}
    else:
        defined.add("NDEBUG")
    for d in defines:
        if "=" in d:
            k, v = d.split("=", 1)
            k = k.strip()
            if v.strip() == "0":
                explicit_zero.add(k)
                defined.discard(k)
            else:
                defined.add(k)
        else:
            defined.add(d.strip())

    all_files = []
    for d, _, fs in os.walk(dlls_root):
        for f in sorted(fs):
            if f.lower().endswith((".h", ".cpp")) and f.lower() not in FULL_CLIENT_ONLY:
                all_files.append(os.path.normpath(os.path.join(d, f)))

    raw_by_path = {}
    classes = {}        # cls -> {path, rel, base, brace_idx, methods: {name: [entries]}}
    defined_in = {}     # (cls, method) -> cpp_path
    class_def_cpp = {}  # cls -> cpp_path
    set_targets = set() # (cls_or_none, method)
    includes_by_cpp = {}

    for path in all_files:
        with open(path, encoding="latin-1") as f:
            raw = f.read()
        raw_by_path[path] = raw
        clean = _strip_disabled_pp_preserve_offsets(_strip_cpp_preserve_offsets(raw), defined, explicit_zero)
        rel = os.path.relpath(path, dlls_root)
        is_cpp = path.lower().endswith(".cpp")
        if is_cpp:
            includes_by_cpp[path] = {os.path.basename(inc).lower() for inc in INCLUDE_RE.findall(raw)}

        # Line-by-line scan tracking brace depth, class scope, access level, and exact char offsets.
        depth = 0
        stack = []      # [cls_name, start_depth, access]
        pending = None  # (cls_name, kw, base_name)
        pos = 0
        for line in clean.splitlines(keepends=True):
            if not stack:
                # Match class/struct definition header (reject forward decls and variable declarations).
                cm = re.match(r"^\s*(class|struct)\s+(\w+)\s*(?::\s*([^{;]+))?(?:\{|$|\r|\n)", line)
                if cm and not re.match(r"^\s*friend\b", line):
                    bases = (cm.group(3) or "").strip()
                    bm = re.search(r"(?:public|protected|private)?\s*(\w+)", bases) if bases else None
                    pending = (cm.group(2), cm.group(1), bm.group(1) if bm else None)
            if pending and "{" not in line and ";" in line:
                pending = None

            if stack and depth == stack[-1][1] + 1:
                cur_cls, cur_d, cur_acc = stack[-1]
                am = re.match(r"^\s*(public|protected|private)\s*:", line)
                if am:
                    stack[-1][2] = am.group(1)
                    cur_acc = am.group(1)
                else:
                    # Capture EXPORT declarations and any void callback declarations for Set* target resolution.
                    is_exp = bool(re.search(r"\bEXPORT\b", line))
                    mname = None
                    if is_exp:
                        mm = re.search(r"\bEXPORT\s+(\w+)\s*\(|\b(\w+)\s+EXPORT\s*\(", line)
                        mname = (mm.group(1) or mm.group(2)) if mm else None
                        if not mname:
                            mm2 = re.search(r"\bEXPORT\s+[\w\s\*&]+?\b(\w+)\s*\(", line)
                            mname = mm2.group(1) if mm2 else None
                    elif re.search(r"\bvoid\s+(\w+)\s*\(", line) and not re.match(r"^\s*typedef\b", line):
                        mm3 = re.search(r"\bvoid\s+(\w+)\s*\(", line)
                        mname = mm3.group(1) if mm3 else None
                    if mname and mname != cur_cls:
                        # Determine inline ({ before ;) and pure virtual (= 0;) by scanning ahead in clean.
                        tail = clean[pos:pos + 256]
                        lp = tail.find("(")
                        after = tail[lp + 1:] if lp >= 0 else tail
                        semi = after.find(";")
                        brace = after.find("{")
                        is_inline = brace >= 0 and (semi < 0 or brace < semi)
                        is_pure = (not is_inline) and semi >= 0 and bool(re.search(r"=\s*0\s*$", after[:semi]))
                        classes[cur_cls]["methods"].setdefault(mname, []).append({
                            "access": cur_acc, "export": is_exp, "inline": is_inline, "pure": is_pure,
                        })
            elif is_cpp and depth == 0:
                dm = re.match(r"^\s*(?:virtual\s+|static\s+|inline\s+)*(?:[\w\*&]+\s+)*(?:EXPORT\s+)?(\w+)\s*::\s*(\w+)\s*\(", line)
                if dm:
                    c, m = dm.group(1), dm.group(2)
                    if c != m:
                        tail = clean[pos:pos + 256]
                        semi = tail.find(";")
                        brace = tail.find("{")
                        if brace >= 0 and (semi < 0 or brace < semi):
                            defined_in.setdefault((c, m), path)
                            class_def_cpp.setdefault(c, path)

            if is_cpp:
                for sm in re.finditer(r"\bSet(?:Think|Touch|Use|Blocked|MoveDone)\s*\(\s*&?\s*(?:(\w+)\s*::\s*)?(\w+)\s*\)", line):
                    if sm.group(2) not in ("NULL", "0", "a", "func"):
                        set_targets.add((sm.group(1), sm.group(2)))

            for off, ch in enumerate(line):
                if ch == "{":
                    if pending:
                        cname, kw, base = pending
                        acc = "public" if kw == "struct" else "private"
                        stack.append([cname, depth, acc])
                        classes.setdefault(cname, {
                            "path": path, "rel": rel, "base": base,
                            "brace_idx": pos + off, "methods": {},
                        })
                        pending = None
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if stack and stack[-1][1] == depth:
                        stack.pop()
            pos += len(line)

    # Collect (cls, method) pairs to register: every EXPORT method plus every qualified Set* target.
    wanted = set()
    for cls, info in classes.items():
        for mname, decls in info["methods"].items():
            if any(d["export"] for d in decls):
                wanted.add((cls, mname))
    for cls, mname in set_targets:
        if not cls:
            continue
        cur = cls
        seen = set()
        while cur and cur in classes and cur not in seen:
            seen.add(cur)
            if mname in classes[cur]["methods"]:
                wanted.add((cur, mname))
                break
            cur = classes[cur]["base"]

    # Assign each actually-defined target to its home .cpp and record required friend declarations.
    by_home = {}          # home_cpp -> [(cls, method)]
    friends_by_file = {}  # decl_file -> {cls: set(unit_fn)}
    skipped_undef = 0
    for cls, mname in sorted(wanted):
        info = classes.get(cls)
        if not info:
            continue
        decls = info["methods"].get(mname, [])
        if not decls or len(decls) != 1:
            # Skip overloaded names to avoid ambiguous &cls::fn casts (none exist in OpFor).
            continue
        decl = decls[0]
        if decl["pure"]:
            continue
        is_defined = decl["inline"] or ((cls, mname) in defined_in)
        if not is_defined:
            skipped_undef += 1
            continue
        if info["path"].lower().endswith(".cpp"):
            home = info["path"]
        elif (cls, mname) in defined_in:
            home = defined_in[(cls, mname)]
        elif cls in class_def_cpp:
            home = class_def_cpp[cls]
        else:
            hdr = os.path.basename(info["path"]).lower()
            home = next((c for c, incs in sorted(includes_by_cpp.items()) if hdr in incs), None)
        if not home:
            continue
        by_home.setdefault(home, []).append((cls, mname))
        if decl["access"] != "public":
            rel_home = os.path.relpath(home, dlls_root)
            unit_fn = "HLDC_SR_" + re.sub(r"[^A-Za-z0-9_]", "_", os.path.splitext(rel_home)[0])
            friends_by_file.setdefault(info["path"], {}).setdefault(cls, set()).add(unit_fn)

    total_exports = sum(len(v) for v in by_home.values())
    if total_exports > 4096:
        sys.exit("write_save_exports: %d functions exceed HLDC_MAX_EXPORTS (4096)" % total_exports)

    sr_root = os.path.join(gen, "sr")
    staged_paths = set()
    staged_srcs = {}
    staged_inc_dirs = set()
    unit_fns = []

    def inject_friends(orig_path, text):
        clss = friends_by_file.get(orig_path)
        if not clss:
            return text
        edits = []
        for cls, fns in clss.items():
            idx = classes[cls]["brace_idx"] + 1
            snippet = "".join("\n\tfriend void %s( void );" % fn for fn in sorted(fns))
            edits.append((idx, snippet))
        for idx, snippet in sorted(edits, reverse=True):
            text = text[:idx] + snippet + text[idx:]
        return text

    # Stage headers needing friend declarations.
    for hdr_path in sorted(p for p in friends_by_file if p.lower().endswith(".h")):
        rel = os.path.relpath(hdr_path, dlls_root)
        dst = os.path.normpath(os.path.join(sr_root, rel))
        text = _rewrite_parent_includes(inject_friends(hdr_path, raw_by_path[hdr_path]), os.path.dirname(hdr_path))
        _write_if_changed(dst, text)
        staged_paths.add(dst)
        staged_inc_dirs.add(os.path.dirname(dst))

    # Stage home .cpp files with their friend declarations (if any) and HLDC_SR_* registrar appended.
    for home in sorted(by_home):
        rel = os.path.relpath(home, dlls_root)
        unit_fn = "HLDC_SR_" + re.sub(r"[^A-Za-z0-9_]", "_", os.path.splitext(rel)[0])
        unit_fns.append(unit_fn)
        dst = os.path.normpath(os.path.join(sr_root, rel))
        body = _rewrite_parent_includes(inject_friends(home, raw_by_path[home]), os.path.dirname(home))
        regs = "\n".join('\tHLDC_SR_REGISTER( "%s::%s", %s, %s );' % (c, m, c, m) for c, m in by_home[home])
        registrar = "\n\n/* generated by build_dc.py: save/restore function-pointer registration */\nvoid %s( void )\n{\n%s\n}\n" % (unit_fn, regs)
        _write_if_changed(dst, body + registrar)
        staged_paths.add(dst)
        staged_srcs[home] = dst

    # Remove any stale staged files from previous runs.
    if os.path.isdir(sr_root):
        for d, _, fs in os.walk(sr_root):
            for f in fs:
                p = os.path.normpath(os.path.join(d, f))
                if p not in staged_paths:
                    os.remove(p)

    # Emit dispatcher hldc_exports.cpp.
    externs = "\n".join("void %s( void );" % u for u in unit_fns)
    calls = "\n".join("\t%s();" % u for u in unit_fns)
    dispatcher = (
        "/* generated by build_dc.py: save/restore export table for SDK 2.x server code */\n"
        + externs + "\n\n"
        "void HLDC_RegisterAllExports( void )\n{\n"
        + calls + "\n}\n"
    )
    _write_if_changed(os.path.join(gen, "hldc_exports.cpp"), dispatcher)
    n_friends = sum(len(fns) for clss in friends_by_file.values() for fns in clss.values())
    print("save exports: %d functions across %d units (%d friend decls, %d undefined skipped)" %
          (total_exports, len(unit_fns), n_friends, skipped_undef))
    if staged_inc_dirs:
        staged_inc_dirs.add(os.path.normpath(sr_root))
    return {"srcs": staged_srcs, "inc_dirs": sorted(staged_inc_dirs), "count": total_exports, "units": len(unit_fns)}


def full_server_project(p, server, gen, sr=None):
    """The game project compiles the mod's own complete server instead of the DC SDK 1.0 game code."""
    toks = split(p["cpp"])
    keep, i = [], 0
    while i < len(toks):
        if toks[i] == "/I":
            i += 2
            continue
        keep.append(toks[i])
        i += 1
    dlls_dirs = [d for d, _, _ in os.walk(os.path.join(server, "dlls"))]  # dlls/ and mod subfolders (dlls/gearbox)
    sr_inc = sr["inc_dirs"] if sr else []
    inc = [os.path.join(GLUE, "include")] + sr_inc + dlls_dirs + \
          [os.path.join(server, d) for d in ("engine", "common", "pm_shared", "public", "game_shared")] + [gen]
    p["cpp"] = subprocess.list2cmdline(keep + [x for d in inc for x in ("/I", d)] + ["/FI" + os.path.join(GLUE, "hldc_full_compat.h")])
    srcs = [os.path.join(d, f) for d, _, fs in os.walk(os.path.join(server, "dlls")) for f in fs
            if f.endswith(".cpp") and f.lower() not in FULL_CLIENT_ONLY]
    if sr:
        srcs = [sr["srcs"].get(os.path.normpath(s), s) for s in srcs]
    srcs += [os.path.join(server, "game_shared", "voice_gamemgr.cpp"), os.path.join(server, "public", "safe_snprintf.c"),
             os.path.join(GLUE, "hldc_glue_entry.cpp"), os.path.join(GLUE, "hldc_glue_crt.c"),
             os.path.join(gen, "hldc_engfuncs.cpp"), os.path.join(gen, "hldc_engaddr.c"), os.path.join(gen, "hldc_exports.cpp")]
    # pm_shared/*.c are not built: the DC engine does its own movement; the few pieces the server uses
    # (PM_memfgets, PM_FindTextureType, table slots for PM_Init/PM_Move) are in hldc_glue_crt.c.
    p["files"] = [{"path": s, "add": [], "sub": [], "exclude": False} for s in srcs]


def filter_entities_by_lib(gen, lib, dumpbin, env):
    """Keep only LINK_ENTITY_TO_CLASS factories the compiled game library really defines (preprocessor
    conditions decide, so reading the source cannot)."""
    if not os.path.isfile(lib):
        sys.exit("filter_entities_by_lib: missing game library " + lib)
    r = subprocess.run([dumpbin, "/linkermember:1", lib], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit("dumpbin failed on %s:\n%s" % (lib, r.stdout.decode("latin-1")[-1000:]))
    defined = set(re.findall(r"\s_(\w+)\s*$", r.stdout.decode("latin-1"), re.M))
    path = os.path.join(gen, "mod_entities.inc")
    names = re.findall(r"HLDC_MOD_ENTITY\( (\w+) \)", open(path).read())
    keep = [n for n in names if n in defined]
    with open(path, "w") as f:
        f.write("".join("HLDC_MOD_ENTITY( %s )\n" % n for n in keep))
    print("entity table: %d classes in the game library (%d declared in disabled code)" % (len(keep), len(names) - len(keep)))


GUARD = re.compile(r"^\s*#\s*(?:pragma\s+once|ifndef\s+\w+|if\s+!\s*defined)", re.M)


def add_pragma_once(path):
    """Mod builds only: give a guard-less SDK header '#pragma once' in the merged tree."""
    text = open(path, encoding="latin-1").read()
    first = re.search(r"^\s*#", text, re.M)
    if first and not GUARD.match(text, first.start()):
        st = os.stat(path)
        open(path, "w", encoding="latin-1", newline="").write("#pragma once\r\n" + text)
        os.utime(path, (st.st_atime, st.st_mtime))  # keep the source's time so dependents do not all rebuild


def add_mod_sources(p, proj, trees, overlays):
    """Point a game project at its merged tree: SDK files keep their per-file flags, new mod files are added."""
    for key, (src, _) in SRC_TREES.items():
        if key in trees:
            rel = "../" + src
            p["cpp"] = p["cpp"].replace('"%s"' % rel, '"%s"' % trees[key]).replace(rel.replace("/", "\\"), trees[key])
    tree = trees.get(proj)
    if not tree:
        return
    p["cpp"] += ' /FI"%s"' % os.path.join(ROOT, "tools", "hlsdk_compat.h")
    listed = set()
    for f in p["files"]:
        base = os.path.basename(f["path"])
        if os.path.exists(os.path.join(tree, base)):
            f["path"] = os.path.join(tree, base)
            listed.add(base.lower())
    for f in sorted(os.listdir(tree)):
        if f.lower().endswith((".c", ".cpp")) and f.lower() not in listed and f.lower() in overlays.get(proj, ()):
            p["files"].append({"path": os.path.join(tree, f), "add": [], "sub": [], "exclude": False})


def write_mod_tables(gen, server_sources, full_table=False):
    """mod_entities.inc / mod_saveexports.inc: only names the base game does not already have
    (full_table: every class, because a full SDK 2.x server replaces the base game's)."""
    base_ents = set() if full_table else set(re.findall(r'\{ "(\w+)", \w+ \}', open(os.path.join(ROOT, "src", "engine", "entityclass.c")).read()))
    base_saves = set(re.findall(r"SAVE_EXPORT\((\w+)\)", open(os.path.join(ROOT, "src", "halflife", "saveexports.inc")).read()))
    ents, saves = [], []
    for src in server_sources:
        text = open(src, encoding="latin-1").read()
        ents += [n for n in re.findall(r"^\s*LINK_ENTITY_TO_CLASS\s*\(\s*(\w+)", text, re.M) if n not in base_ents]
        saves += [n for n in re.findall(r"^void\s+SR_Register_(\w+)\s*\(\s*void\s*\)", text, re.M) if n not in base_saves]
    with open(os.path.join(gen, "mod_entities.inc"), "w") as f:
        f.write("".join("HLDC_MOD_ENTITY( %s )\n" % n for n in sorted(set(ents))))
    with open(os.path.join(gen, "mod_saveexports.inc"), "w") as f:
        f.write("".join("SAVE_EXPORT(%s)\n" % n for n in sorted(set(saves))))
    print("mod tables: %d new entities, %d save registrations" % (len(set(ents)), len(set(saves))))


def c_str(s):
    return '"%s"' % re.sub(r'[^ -~]', "", s).replace("\\", "\\\\").replace('"', "'")[:60]


def write_mod_menu(gen, mods):
    """In-game Mods page: 0x11f on the main menu, one item per mod that has a start map."""
    items = ['\t{ 0x11f, "Mods", "menu mods", "Play an installed mod" },\n']
    ids = []
    n = 0
    for m in mods:
        start = m["lib"].get("startmap")
        if not start or n >= 16:
            continue
        cmd = '"startgame %s\\nskill 2\\nmap %s"' % (m["name"].lower(), re.sub(r"[^\w]", "", start))
        desc = m["lib"].get("type") or m["name"]
        items.append("\t{ 0x%x, %s, %s, %s },\n" % (0x120 + n, c_str(m["lib"].get("game", m["name"]).strip()), cmd, c_str(desc)))
        ids.append("0x%x," % (0x120 + n))
        n += 1
    with open(os.path.join(gen, "mod_menu_items.inc"), "w") as f:
        f.write("".join(items))
    with open(os.path.join(gen, "mod_menu_ids.inc"), "w") as f:
        f.write("\t\t  " + " ".join(ids) + "\n")
    print("mod menu: %d entries" % n)


def dc_valve_files(proto):
    """Lower-case relative paths the prototype provides under valve/ (loose files and pak0.pak)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gdi_manifest
    g = gdi_manifest.Gdi(proto)
    have, pak = set(), None
    for path, lba, size in gdi_manifest.walk(g, *gdi_manifest.root(g)):
        if path.upper().startswith("VALVE/"):
            have.add(path[6:].lower())
            if path.upper() == "VALVE/PAK0.PAK":
                pak = (lba, size)
    if pak:
        head = g.read(pak[0], 12)
        dirofs, dirlen = struct.unpack("<ii", head[4:12])
        d = g.read(pak[0] + dirofs // 2048, dirofs % 2048 + dirlen)[dirofs % 2048:]
        for i in range(0, dirlen, 64):
            have.add(d[i:i + 56].split(b"\0")[0].decode("latin-1").replace("\\", "/").lower())
    return have


def pak_entries(path):
    """(name, offset, length) of each file in a Quake/GoldSrc .pak."""
    with open(path, "rb") as f:
        head = f.read(12)
        if head[:4] != b"PACK":
            return []
        dirofs, dirlen = struct.unpack("<ii", head[4:12])
        f.seek(dirofs)
        d = f.read(dirlen)
    return [(d[i:i + 56].split(bytes(1))[0].decode("latin-1").replace("\\", "/").lower(),) + struct.unpack("<ii", d[i + 56:i + 64])
            for i in range(0, dirlen, 64)]


def bsp_resources(data):
    """WADs, models, sprites and sounds a BSP's entities ask for (data = whole .bsp bytes)."""
    if len(data) < 12 or struct.unpack("<i", data[:4])[0] != 30:
        return set(), set()
    ofs, ln = struct.unpack("<ii", data[4:12])
    ents = data[ofs:ofs + ln].decode("latin-1", "replace")
    wads = set()
    m = re.search(r'"wad"\s+"([^"]*)"', ents)
    if m:
        wads = {os.path.basename(w.replace("\\", "/")).lower() for w in m.group(1).split(";") if w.strip()}
    files = set()
    for v in re.findall(r'"[^"]*"\s+"([^"]+\.(?:mdl|spr|wav))"', ents, re.I):
        v = v.replace("\\", "/").lstrip("/").lower()
        files.add(v if v.startswith(("models/", "sprites/")) else "sound/" + v.lstrip("!*"))
    return wads, files


def stage_mod(m, stage, pc_valve, dc_have):
    root, dst_root = m["data"], os.path.join(stage, m["name"])
    if not os.path.isdir(root):
        return 0
    total, loose = 0, {}
    for dirpath, dirs, files in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        if m["kind"] == "content":
            dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS]
        dst = os.path.join(dst_root, *(p.upper() for p in rel.split(os.sep) if p != "."))
        os.makedirs(dst, exist_ok=True)
        for fn in files:
            if os.path.splitext(fn)[1].lower() in SKIP_EXT:
                continue
            src = os.path.join(dirpath, fn)
            loose[os.path.relpath(src, root).replace(os.sep, "/").lower()] = src
            if fn.lower().endswith(".tga") and rel.replace("\\", "/").lower() == "gfx/env":
                # R_LoadSkys reads only VQ .pvr faces (faces inside the mod's packs are converted below)
                out = os.path.join(dst, fn[:-4].upper() + ".PVR")
                sky_pvr.convert(src, out)
                total += os.path.getsize(out)
                print("  %s: sky %s -> %s" % (m["name"], fn, os.path.basename(out)))
                continue
            shutil.copy2(src, os.path.join(dst, fn.upper()))
            total += os.path.getsize(src)
    # Match COM_AddGameDirectory: only consecutive numbered packs are mounted.
    # Later packs override earlier ones, and loose files override every pack.
    packed = {}
    index = 0
    while "pak%d.pak" % index in loose:
        pak = loose["pak%d.pak" % index]
        for name, ofs, length in pak_entries(pak):
            packed[name] = (pak, ofs, length)
        index += 1
    for name, (pak, ofs, length) in sorted(packed.items()):
        if name.startswith("gfx/env/") and name.endswith(".tga") and name not in loose:
            # loose files are searched before packs, so a converted face replaces the packed TGA
            out = os.path.join(dst_root, "GFX", "ENV", os.path.basename(name)[:-4].upper() + ".PVR")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(pak, "rb") as source:
                source.seek(ofs)
                sky_pvr.convert(source.read(length), out)
            total += os.path.getsize(out)
            print("  %s: sky %s (pak) -> %s" % (m["name"], name, os.path.basename(out)))

    mod_have = loose.keys() | packed.keys()
    for name in sorted(n for n in mod_have if n.endswith(".mdl")):
        # big single-group models: animations into demand-loaded <name>NN.mdl groups (studio_split.py)
        if name in loose:
            with open(loose[name], "rb") as source:
                res = studio_split.split(source.read(), name, mod_have)
        else:
            pak, ofs, length = packed[name]
            with open(pak, "rb") as source:
                source.seek(ofs)
                res = studio_split.split(source.read(length), name, mod_have)
        if not res or any(g in mod_have for g, _ in res[1]):
            continue
        for path, data in [(name, res[0])] + res[1]:
            out = os.path.join(dst_root, *path.upper().split("/"))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "wb") as f:
                f.write(data)
            total += len(data)
        print("  %s: %s animations -> %d sequence groups" % (m["name"], name, len(res[1])))
    wads, files = set(), set()
    for name in sorted(mod_have):
        if not name.endswith(".bsp"):
            continue
        if name in loose:
            with open(loose[name], "rb") as source:
                data = source.read()
        else:
            pak, ofs, length = packed[name]
            with open(pak, "rb") as source:
                source.seek(ofs)
                data = source.read(length)
        w, f = bsp_resources(data)
        lt2 = name[:-4] + ".lt2"
        # compact lightmaps like the retail maps (lt2_grid.py); without one the engine would also pick up valve's same-named .lt2
        if lt2 not in mod_have:
            out = lt2_grid.build(data)
            if out:
                path = os.path.join(dst_root, *lt2.upper().split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as o:
                    o.write(out)
                total += len(out)
        wads.update(w)
        files.update(f)
    want = wads - mod_have
    for f in files:
        if f not in mod_have and f not in dc_have:
            want.add(f)
            if f.endswith(".mdl"):  # texture and sequence-group companions
                base = f[:-4]
                want |= {base + s + ".mdl" for s in ["t"] + ["%02d" % i for i in range(1, 10)]
                         if os.path.exists(os.path.join(pc_valve, base + s + ".mdl"))}
    pc_pak = {}
    for pak in sorted(glob.glob(os.path.join(pc_valve, "pak*.pak")), reverse=True):  # higher pak wins
        for name, ofs, ln in pak_entries(pak):
            pc_pak.setdefault(name, (pak, ofs, ln))
    if m.get("code"):
        # SDK game code reads studio headers itself (GetAnimationEvent, LookupSequence...) and only knows PC v10;
        # the DC disc's own models are the console format, so a game-code mod gets every PC model it lacks.
        want |= {n for n in pc_pak if n.startswith("models/") and n.endswith(".mdl")}
    for f in list(want):
        if f.endswith(".mdl"):  # companions inside the PC pak
            want |= {n for n in pc_pak if n.startswith(f[:-4]) and re.match(r"^(t|\d\d)\.mdl$", n[len(f) - 4:])}
    for f in sorted(want - mod_have):
        src = os.path.join(pc_valve, f)
        dst = os.path.join(dst_root, *f.upper().split("/"))
        if os.path.exists(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            total += os.path.getsize(src)
        elif f in pc_pak:
            pak, ofs, ln = pc_pak[f]
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(pak, "rb") as pf, open(dst, "wb") as out:
                pf.seek(ofs)
                out.write(pf.read(ln))
            total += ln
        else:
            if f.endswith((".wad", ".mdl")):
                print("  %s: WARNING %s not found anywhere (map may fail to load)" % (m["name"], f))
            continue
        print("  %s: added %s from PC valve" % (m["name"], f))
        if f.endswith(".mdl"):
            with open(dst, "rb") as source:
                res = studio_split.split(source.read(), f, mod_have | want)
            if res:
                for path, data in [(f, res[0])] + res[1]:
                    out = os.path.join(dst_root, *path.upper().split("/"))
                    with open(out, "wb") as o:
                        o.write(data)
                    total += len(data)
                print("  %s: %s animations -> %d sequence groups" % (m["name"], f, len(res[1])))
    return total


def master_gdi(a, exe, mod):
    """Copy the prototype disc with the new EXE (and mod data) overlaid. The prototype is only read."""
    out = os.path.abspath(a.gdi)
    stage = out + "_stage"
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    os.makedirs(stage)
    os.makedirs(out, exist_ok=True)
    shutil.copy2(exe, os.path.join(stage, "HALFLIFE_DC.EXE"))
    dc_have = dc_valve_files(a.proto) if mod else set()
    extra = sum(stage_mod(m, stage, a.pc_valve, dc_have) for m in (mod["mods"] if mod else []))
    base = GD_BASE_BYTES
    print("disc data: %.0f MB of %.0f MB" % ((base + extra) / 1e6, GD_HD_BYTES / 1e6))
    if base + extra > GD_HD_BYTES:
        sys.exit("too much data for one GD-ROM: drop a mod")
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    r = subprocess.run([os.path.join(ROOT, "utils", "buildgdi.exe"), "-rebuild", "-gdi", a.proto,
                        "-data", stage, "-output", out], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    gdi = os.path.join(out, "disc.gdi")
    if r.returncode or not os.path.exists(gdi):
        sys.exit("buildgdi failed:\n" + r.stdout.decode("latin-1")[-2000:])
    print("GDI: " + gdi)
    return gdi


if __name__ == "__main__":
    main()
