#!/usr/bin/env python3
"""Port a FWGS hlsdk-portable mod branch onto the Dreamcast game code.

For every dlls/ or cl_dll/ file the branch changes relative to its merge-base with master:
  - file also exists in the DC tree -> three-way merge (ours = DC file, base = master, theirs = branch),
  - file is new                     -> copied as-is.
Writes mods/<name>/dlls (server) and mods/<name>/cl_dlls (client) plus PORT.md (what came from where,
which files still contain conflict markers). Files the DC tree has no counterpart for (client weapon
prediction, build scripts) are listed, not copied.

usage: port_hlsdk_mod.py <hlsdk-portable repo> <branch> <mod name> [--force]
"""
import os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DC = {"dlls": os.path.join(ROOT, "src", "halflife"), "cl_dll": os.path.join(ROOT, "src", "client"), "pm_shared": os.path.join(ROOT, "src", "halflife")}
OUT = {"dlls": "dlls", "cl_dll": "cl_dlls", "pm_shared": "dlls"}  # pm_shared: headers only (DC movement is in the engine)
SRC_EXT = (".c", ".cpp", ".h")


def git(repo, *args):
    return subprocess.run(["git", "-C", repo] + list(args), stdout=subprocess.PIPE, check=True).stdout


CONFLICT = re.compile(rb"<<<<<<< dc\r?\n(.*?)=======\r?\n(.*?)>>>>>>> [^\r\n]*\r?\n", re.S)


# Lines that are Dreamcast-port specific and must not be lost to the branch side.
DC_SPECIFIC = re.compile(rb"SR_Register|SR_REGISTER|SR_FRIEND|SAVE_EXPORT|HLDC_|\bDC_|_DC\b|Dreamcast|Mnemo|MNEMO|_WIN32_WCE")


def auto_resolve(text):
    """Resolve a conflict to the branch (mod) side unless the DC side carries Dreamcast-specific code.
    The mod EXE should behave like the mod; DC-only adaptations are left marked for a human."""
    left = [0]

    def pick(m):
        if not DC_SPECIFIC.search(m.group(1)):
            return m.group(2)
        left[0] += 1
        return m.group(0)
    return CONFLICT.sub(pick, text), left[0]


FRIEND = re.compile(rb"^\s*friend void SR_Register_\w+\( void \); //SR_FRIEND\r?\n", re.M)
CLASS = re.compile(rb"^class (\w+)\b", re.M)


def fix_guard(path, text):
    """A DC header without an include guard merged with a branch that added one ends up with only the
    closing '#endif // X_H'. Add the opening '#ifndef X_H / #define X_H' after the leading comments."""
    if not path.endswith(".h"):
        return text
    opens = len(re.findall(rb"^\s*#\s*if", text, re.M))
    closes = len(re.findall(rb"^\s*#\s*endif", text, re.M))
    top = re.search(rb"^\s*#\s*(?:ifndef\s+(\w+)|if\s+!\s*defined\s*\(\s*(\w+)\s*\))\s*\r?\n\s*#\s*define\s+(\w+)", text, re.M)
    if opens == closes + 1 and top and (top.group(1) or top.group(2)) == top.group(3):
        return text.rstrip() + b"\r\n#endif // %s\r\n" % top.group(3)  # the opening half came over, the closing did not
    m = re.search(rb"^\s*#\s*endif\s*//\s*(\w+_H)\s*$(?![\s\S]*\S)", text, re.M)
    if closes != opens + 1 or not m or re.search(rb"#\s*ifndef\s+" + m.group(1) + rb"\b", text):
        return text
    head = re.match(rb"(?:\s*(?:/\*[\s\S]*?\*/|//[^\n]*\n))*", text).end()
    guard = b"\r\n#ifndef %s\r\n#define %s\r\n" % (m.group(1), m.group(1))
    return text[:head] + guard + text[head:]


def second_pass(dst):
    """Resolve the two DC-specific conflict shapes every hlsdk-portable port hits:
    - the DC generated save/restore block vs new branch code: keep both;
    - a class the branch moved into a header: take the branch side and move the DC SR_FRIEND lines
      into the header's class definition (SR_Register_* needs them to take private member addresses)."""
    files = {}
    for sub in ("dlls", "cl_dlls"):
        d = os.path.join(dst, sub)
        if os.path.isdir(d):
            files.update({os.path.join(d, f): None for f in os.listdir(d)})
    headers = [f for f in files if f.endswith(".h")]
    left = {}
    for path in files:
        text = open(path, "rb").read()
        count = [0]

        def fix(m):
            dc, theirs = m.group(1), m.group(2)
            if b"GENERATED SAVE-RESTORE EXPORTS" in dc:
                return dc + theirs
            cls = CLASS.search(dc)
            friends = FRIEND.findall(dc)
            if cls and friends and not CLASS.search(theirs):
                for h in headers:
                    ht = open(h, "rb").read()
                    hm = re.search(rb"^class " + cls.group(1) + rb"\b[^{;]*\{\r?\n", ht, re.M)
                    if hm:
                        if friends[0] not in ht:
                            ht = ht[:hm.end()] + b"".join(friends) + ht[hm.end():]
                            open(h, "wb").write(ht)
                        return theirs
            count[0] += 1
            return m.group(0)
        text = CONFLICT.sub(fix, text)
        text = fix_guard(path, text)
        open(path, "wb").write(text)
        if count[0]:
            left[os.path.basename(path)] = count[0]
    return left


FULL_DIRS = ("dlls", "engine", "common", "pm_shared", "public", "game_shared")
# Small source fixes every hlsdk-portable mod needs on the Dreamcast compiler: (file, find, replace).
FULL_FIXES = [
    ("public/build.h", "#elif defined __s390x__",
     "#elif defined _SH4_ // Dreamcast: Windows CE on the Hitachi SH-4 (HLDC)\n\t#define XASH_SH4 1\n#elif defined __s390x__"),
    # C89: the SH-4 C compiler wants declarations before statements (the only such spot in pm_shared.c)
    ("pm_shared/pm_shared.c", "char *PM_memfgets( byte *pMemFile, int fileSize, int *pFilePos, char *pBuffer, int bufferSize )\n{\n",
     "char *PM_memfgets( byte *pMemFile, int fileSize, int *pFilePos, char *pBuffer, int bufferSize )\n{\n\tint i, last, stop;\t// HLDC: C89\n"),
    ("pm_shared/pm_shared.c", "\tint i = *pFilePos;\n\tint last = fileSize;\n\n\t// fgets always NULL terminates, so only read bufferSize-1 characters\n"
     "\tif( last - *pFilePos > ( bufferSize - 1 ) )\n\t\tlast = *pFilePos + ( bufferSize - 1 );\n\n\tint stop = 0;",
     "\ti = *pFilePos;\n\tlast = fileSize;\n\n\t// fgets always NULL terminates, so only read bufferSize-1 characters\n"
     "\tif( last - *pFilePos > ( bufferSize - 1 ) )\n\t\tlast = *pFilePos + ( bufferSize - 1 );\n\n\tstop = 0;"),
    ("dlls/cbase.h", "operator int ();\n\n\toperator CBaseEntity *();",
     "operator int ();\n\tint operator ! () { return !Get(); }\t// HLDC: the SH-4 compiler finds !handle ambiguous\n\n\toperator CBaseEntity *();"),
]


def copy_full_server(repo, branch, dst):
    """--full: the branch's complete server code and the SDK headers it uses, unchanged, in <mod>/server.
    The build compiles it on the Dreamcast glue layer (tools/hlsdk_dc) instead of merging it onto the
    SDK 1.0-era DC game code."""
    head = git(repo, "rev-parse", "origin/" + branch).decode().strip()
    files = git(repo, "ls-tree", "-r", "--name-only", head, "--", *FULL_DIRS).decode().split()
    n = 0
    for path in files:
        if not path.lower().endswith((".c", ".cpp", ".h")):
            continue
        out = os.path.join(dst, "server", *path.split("/"))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        data = git(repo, "show", "%s:%s" % (head, path))
        for rel, find, repl in FULL_FIXES:
            if path == rel:
                if find.encode() not in data:
                    sys.exit("FULL_FIXES: %s no longer contains %r" % (rel, find[:60]))
                data = data.replace(find.encode(), repl.encode(), 1)
        open(out, "wb").write(data)
        n += 1
    with open(os.path.join(dst, "server", "SOURCE.md"), "w") as f:
        f.write("Copied from https://github.com/FWGS/hlsdk-portable branch `%s` @ %s (%s), unchanged except the "
                "Dreamcast compiler fixes marked `HLDC` in %s (FULL_FIXES in tools/port_hlsdk_mod.py).\n"
                "Licence: Half-Life 1 SDK licence (Valve).\n"
                % (branch, head[:8], ", ".join(FULL_DIRS), ", ".join(sorted(set(r for r, _, _ in FULL_FIXES)))))
    print("full server: %d files from %s @ %s" % (n, branch, head[:8]))


def main():
    repo, branch, name = sys.argv[1:4]
    dst = os.path.join(ROOT, "mods", name)
    if "--full" in sys.argv:
        copy_full_server(repo, branch, dst)
        return
    if os.path.exists(os.path.join(dst, "PORT.md")) and "--force" not in sys.argv:
        sys.exit("%s already ported (PORT.md exists); pass --force to redo and lose hand fixes" % dst)
    base = git(repo, "merge-base", "origin/master", "origin/" + branch).decode().strip()
    head = git(repo, "rev-parse", "origin/" + branch).decode().strip()
    dc_index = {}
    for top, d in DC.items():
        for f in os.listdir(d):
            dc_index[(top, f.lower())] = os.path.join(d, f)
    changes = git(repo, "diff", "--name-status", base, "origin/" + branch, "--", "dlls", "cl_dll", "pm_shared").decode().splitlines()
    merged, added, conflicts, skipped = [], [], [], []
    for line in changes:
        status, path = line.split("\t")[0], line.split("\t")[-1]
        top = path.split("/")[0]
        if not path.lower().endswith(SRC_EXT) or status.startswith("D"):
            skipped.append((path, "not source" if status[0] != "D" else "deleted upstream"))
            continue
        out_dir = os.path.join(dst, OUT[top])
        os.makedirs(out_dir, exist_ok=True)
        fname = os.path.basename(path)
        theirs = git(repo, "show", "%s:%s" % (head, path))
        ours_path = dc_index.get((top, fname.lower()))
        if status.startswith("A") or ours_path is None:
            if status.startswith("M") and not path.endswith(".h"):
                skipped.append((path, "changed upstream file has no DC counterpart"))
                continue
            open(os.path.join(out_dir, fname), "wb").write(theirs)
            added.append(path)
            continue
        base_blob = git(repo, "show", "%s:%s" % (base, path))
        with tempfile.TemporaryDirectory() as t:
            paths = []
            for label, blob in (("dc", open(ours_path, "rb").read()), ("base", base_blob), ("theirs", theirs)):
                p = os.path.join(t, label)
                open(p, "wb").write(blob.replace(b"\r\n", b"\n"))
                paths.append(p)
            r = subprocess.run(["git", "merge-file", "-p", "-L", "dc", "-L", "hlsdk-master", "-L", branch] + paths,
                               stdout=subprocess.PIPE)
        text, left = auto_resolve(r.stdout) if r.returncode else (r.stdout, 0)
        open(os.path.join(out_dir, os.path.basename(ours_path)), "wb").write(text.replace(b"\n", b"\r\n"))
        merged.append(path)
        if left:
            conflicts.append((os.path.basename(ours_path), left))
    conflicts = sorted(second_pass(dst).items())
    patch = os.path.join(ROOT, "tools", "ports", name + ".patch")   # hand fixes, kept across --force re-runs
    if os.path.exists(patch):
        r = subprocess.run(["git", "-C", ROOT, "apply", "--whitespace=nowarn", patch])
        print("applied %s: %s" % (os.path.relpath(patch, ROOT), "ok" if r.returncode == 0 else "FAILED - fix by hand"))
    with open(os.path.join(dst, "PORT.md"), "w") as f:
        f.write("# %s: port of FWGS hlsdk-portable `%s`\n\n" % (name, branch))
        f.write("Source: https://github.com/FWGS/hlsdk-portable branch `%s` @ %s (merge-base with master %s).\n" % (branch, head[:8], base[:8]))
        f.write("Licence: Half-Life 1 SDK licence (Valve), same as the rest of this tree.\n\n")
        f.write("- merged into the DC file (3-way): %d\n- added: %d\n- skipped: %d\n\n" % (len(merged), len(added), len(skipped)))
        f.write("## Files with merge conflicts (resolve by hand; search for `<<<<<<<`)\n")
        f.writelines("- %s: %d conflict(s)\n" % c for c in conflicts) if conflicts else f.write("none\n")
        f.write("\n## Skipped\n")
        f.writelines("- %s: %s\n" % s for s in skipped)
    print("merged %d, added %d, skipped %d, files with conflicts %d (%d hunks)" %
          (len(merged), len(added), len(skipped), len(conflicts), sum(c[1] for c in conflicts)))


if __name__ == "__main__":
    main()
