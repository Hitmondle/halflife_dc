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
import argparse, os, re, shlex, shutil, subprocess, sys, time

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
        t = re.sub(r'^(/\w+:)"(.*)"$', r"\1\2", t)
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
    ap.add_argument("--mod", help="mod folder (dlls/, cl_dlls/, data/); builds a separate mod EXE")
    ap.add_argument("--gdi", help="also master a GDI into this folder (needs HLDC_PROTO_GDI or --proto)")
    ap.add_argument("--proto", default=os.environ.get("HLDC_PROTO_GDI", r"D:\ROMS\DC\Half-Life\Half-Life.GDI"))
    ap.add_argument("--run", action="store_true", help="boot the mastered GDI in Flycast (HLDC_FLYCAST)")
    a = ap.parse_args()
    fallback = []
    mod = setup_mod(a) if a.mod else None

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
            add_mod_sources(p, mod["sources"].get(name, []))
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
            if a.clean or not os.path.exists(obj) or os.path.getmtime(obj) < os.path.getmtime(src):
                groups.setdefault(tuple(toks), []).append(src)
        for toks, srcs in groups.items():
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
# Mod builds: the mod's game code is compiled into the same static EXE.
# A mod folder holds dlls/*.cpp (server game code), cl_dlls/*.cpp (client),
# data/ (files placed on the disc under /<MODNAME>/). A source file with the
# same name as an SDK file replaces it; others are added.
# ---------------------------------------------------------------------------
MOD_SRC_DIRS = {"halflife": "dlls", "client": "cl_dlls"}


def setup_mod(a):
    root = os.path.abspath(a.mod)
    name = os.path.basename(root.rstrip("\\/")).upper()
    if not re.match(r"^[A-Z0-9_]{1,8}$", name):
        sys.exit("mod folder name must be 1-8 chars A-Z 0-9 _ (ISO9660 directory): " + name)
    if name in ("VALVE", "BARNEY"):
        sys.exit("mod folder may not reuse a campaign directory name: " + name)
    out = "../obj/Mod_" + name
    gen = os.path.normpath(os.path.join(PROJ, out, "gen"))
    os.makedirs(gen, exist_ok=True)
    sources = {}
    for proj, sub in MOD_SRC_DIRS.items():
        d = os.path.join(root, sub)
        if os.path.isdir(d):
            sources[proj] = sorted(os.path.join(d, f) for f in os.listdir(d) if re.search(r"\.(c|cpp)$", f, re.I))
    write_mod_tables(gen, sources.get("halflife", []))
    a.define += ["HLDC_MODS=1", 'HLDC_MOD_DIR="%s"' % name]
    print("mod %s: %s" % (name, ", ".join("%s %d files" % (k, len(v)) for k, v in sources.items()) or "data only"))
    return {"name": name, "root": root, "gen": gen, "out": out, "sources": sources}


def add_mod_sources(p, files):
    by_base = {os.path.basename(f["path"]).lower(): f for f in p["files"]}
    for src in files:
        f = by_base.get(os.path.basename(src).lower())
        if f:
            f["path"] = src            # replaces the SDK file, keeps its per-file flags
        else:
            p["files"].append({"path": src, "add": [], "sub": [], "exclude": False})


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


def master_gdi(a, exe, mod):
    """Copy the prototype disc with the new EXE (and mod data) overlaid. The prototype is only read."""
    out = os.path.abspath(a.gdi)
    stage = out + "_stage"
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    os.makedirs(stage)
    os.makedirs(out, exist_ok=True)
    shutil.copy2(exe, os.path.join(stage, "HALFLIFE_DC.EXE"))
    if mod and os.path.isdir(os.path.join(mod["root"], "data")):
        for dirpath, _, files in os.walk(os.path.join(mod["root"], "data")):
            rel = os.path.relpath(dirpath, os.path.join(mod["root"], "data"))
            dst = os.path.join(stage, mod["name"], *(p.upper() for p in rel.split(os.sep) if p != "."))
            os.makedirs(dst, exist_ok=True)
            for fn in files:
                shutil.copy2(os.path.join(dirpath, fn), os.path.join(dst, fn.upper()))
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
