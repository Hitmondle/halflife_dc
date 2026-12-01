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
import argparse, glob, os, re, shlex, shutil, struct, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sky_pvr  # noqa: E402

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
    for line in out.splitlines():
        if re.search(r"\b(error|fatal error|warning) [A-Z]*\d+", line) and "warning" not in line.lower():
            print(line)
    return r.returncode, out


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

    first = parse_dsp("halflife_dc", a.config)
    objroot = os.path.normpath(os.path.join(PROJ, a.out or (mod and mod["out"]) or first["outdir"]))
    os.makedirs(objroot, exist_ok=True)
    log = open(os.path.join(objroot, "build.log"), "w")
    t0 = time.time()
    errors = 0
    for name in ORDER:
        p = parse_dsp(name, a.config)
        if mod:
            add_mod_sources(p, name, mod["trees"], mod["overlays"])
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
            if a.clean or not os.path.exists(obj) or os.path.getmtime(obj) < newest_dep(src, include_dirs(toks, env)):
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
        missing = [o for o in objs if not os.path.exists(o)]
        if missing:
            print("%s: %d objects missing (first: %s)" % (name, len(missing), missing[0]))
            errors += 1
            continue
        rsp = os.path.join(intdir, name + ".rsp")
        if p["link"] is None:  # static library
            open(rsp, "w").write("\n".join('"%s"' % o for o in objs))
            rc, _ = run([link, "-lib"] + split(p["lib"] or "")
                        + ["/out:" + os.path.join(outdir, name + ".lib"), "@" + rsp], PROJ, log, env)
        else:
            ltoks = split(p["link"])
            ltoks = [("/libpath:" + outdir) if t.lower().startswith("/libpath:") else t for t in ltoks]
            open(rsp, "w").write("\n".join('"%s"' % o for o in objs))
            rc, _ = run([link] + ltoks + ["/out:" + os.path.join(outdir, name + ".exe"),
                                          "/pdb:" + os.path.join(outdir, name + ".pdb"),
                                          "/map:" + os.path.join(outdir, name + ".map"), "@" + rsp], PROJ, log, env)
        if rc:
            errors += 1
        print("%-12s %3d files, %3d compiled, rc=%d" % (name, len(objs), sum(len(v) for v in groups.values()), rc))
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
    out = "../obj/Mod_" + "_".join(m["name"] for m in mods)[:40]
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
    write_mod_tables(gen, mod_files)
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
    return {"mods": mods, "gen": gen, "out": out, "trees": trees, "overlays": overlays, "extra": extra}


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


def write_mod_tables(gen, server_sources):
    """mod_entities.inc / mod_saveexports.inc: only names the base game does not already have."""
    base_ents = set(re.findall(r'\{ "(\w+)", \w+ \}', open(os.path.join(ROOT, "src", "engine", "entityclass.c")).read()))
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
    total, have = 0, set()
    for dirpath, dirs, files in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        if m["kind"] == "content":
            dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS]
        dst = os.path.join(dst_root, *(p.upper() for p in rel.split(os.sep) if p != "."))
        os.makedirs(dst, exist_ok=True)
        for fn in files:
            if os.path.splitext(fn)[1].lower() in SKIP_EXT:
                continue
            if fn.lower().endswith(".tga") and rel.replace("\\", "/").lower() == "gfx/env":
                # R_LoadSkys reads only VQ .pvr faces (faces inside the mod's .pak are converted below)
                out = os.path.join(dst, fn[:-4].upper() + ".PVR")
                sky_pvr.convert(os.path.join(dirpath, fn), out)
                total += os.path.getsize(out)
                print("  %s: sky %s -> %s" % (m["name"], fn, os.path.basename(out)))
                continue
            shutil.copy2(os.path.join(dirpath, fn), os.path.join(dst, fn.upper()))
            total += os.path.getsize(os.path.join(dirpath, fn))
            have.add(fn.lower())
    # Files the mod's maps expect from PC Half-Life that are neither in the mod nor on the DC disc
    # (the DC valve/ has per-map WAD pieces and only the assets the DC campaigns use).
    wads, files, bsps = set(), set(), []
    mod_have = {os.path.relpath(os.path.join(d, f), root).replace("\\", "/").lower()
                for d, _, fs in os.walk(root) for f in fs}
    for rel in sorted(mod_have):
        if rel.endswith(".bsp"):
            bsps.append(open(os.path.join(root, rel), "rb").read())
        elif rel.endswith(".pak") and "/" not in rel:
            with open(os.path.join(root, rel), "rb") as pf:
                for name, ofs, ln in pak_entries(os.path.join(root, rel)):
                    mod_have.add(name)
                    if name.endswith(".bsp"):
                        pf.seek(ofs)
                        bsps.append(pf.read(ln))
                    elif name.startswith("gfx/env/") and name.endswith(".tga"):
                        # loose files are searched before the pak, so a converted face replaces the TGA
                        out = os.path.join(dst_root, "GFX", "ENV", os.path.basename(name)[:-4].upper() + ".PVR")
                        if not os.path.exists(out):
                            os.makedirs(os.path.dirname(out), exist_ok=True)
                            pf.seek(ofs)
                            sky_pvr.convert(pf.read(ln), out)
                            total += os.path.getsize(out)
                            print("  %s: sky %s (pak) -> %s" % (m["name"], name, os.path.basename(out)))
    for data in bsps:
        w, f = bsp_resources(data)
        wads |= w
        files |= f
    want = {w for w in wads if w not in have}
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
    for f in list(want):
        if f.endswith(".mdl"):  # companions inside the PC pak
            want |= {n for n in pc_pak if n.startswith(f[:-4]) and re.match(r"^(t|\d\d)\.mdl$", n[len(f) - 4:])}
    for f in sorted(want):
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
    base = 488940705  # prototype ISO contents (docs/status.md)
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
