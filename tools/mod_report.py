#!/usr/bin/env python3
"""Machine-readable compatibility report for a PC GoldSrc mod folder against the Dreamcast engine.

usage: python -I tools/mod_report.py <mod folder> [...] [--selftest]
Prints one JSON object per mod: game-code class (same rules as the build) and per-file asset findings.
Only checks the engine actually enforces; limits are read from this tree's headers, not copied.
  error: the engine refuses the file (Sys_Error) or the content cannot appear
  warn:  it loads but behaves differently from the PC
"""
import json, os, re, struct, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_dc  # noqa: E402  classify_mod: one source of truth for game-code status


def header_int(rel, name):
    text = open(os.path.join(build_dc.ROOT, rel), encoding="latin-1").read()
    return int(re.search(r"#define\s+%s\s+(0x[0-9a-fA-F]+|\d+)" % name, text).group(1), 0)


SOUNDDATA = header_int("src/audio/audio_mgr.h", "MAX_SOUNDDATA")
BSP_OK = (29, header_int("src/engine/bspfile.h", "BSPVERSION"))  # Q1BSP_VERSION is also accepted
STUDIO = header_int("src/engine/studio.h", "STUDIO_VERSION")
SPRITE = header_int("src/engine/spritegn.h", "SPRITE_VERSION")


def check_bsp(b):
    if len(b) < 4 + 15 * 8:  # version + HEADER_LUMPS lump_t
        return "error", "truncated BSP header"
    ver = struct.unpack_from("<i", b)[0]
    if ver not in BSP_OK:
        return "error", "BSP version %d: engine stops with Sys_Error (accepts %s)" % (ver, BSP_OK)
    return None


def check_versioned(b, magic, want, outcome):
    if b[:4] != magic:
        return None
    if len(b) < 8:  # the loaders read the version without a size check
        return "error", "truncated %s header (%d bytes): engine reads past the end of the file" % (magic.decode(), len(b))
    ver = struct.unpack_from("<i", b, 4)[0]
    return ("error", "version %d: %s" % (ver, outcome)) if ver != want else None


def check_mdl(b):
    return check_versioned(b, b"IDST", STUDIO, "engine replaces the studio model with an empty one")


def check_spr(b):
    return check_versioned(b, b"IDSP", SPRITE, "engine stops with Sys_Error loading the sprite")


def check_wav(b):
    """Walk RIFF chunks the way S_LoadDSoundBuffer does: 'data' size and 'smpl' (DC loop) vs 'cue ' (PC loop)."""
    if b[:4] != b"RIFF" or b[8:12] != b"WAVE":
        return "warn", "not a RIFF WAVE file"
    pos, end, data, smpl, cue = 12, min(len(b), struct.unpack_from("<I", b, 4)[0] + 8), None, False, False
    while pos + 8 <= end:
        cid, ln = b[pos:pos + 4], struct.unpack_from("<I", b, pos + 4)[0]
        if cid == b"data":
            data = ln
        smpl |= cid == b"smpl"
        cue |= cid == b"cue "
        pos += 8 + ln + (ln & 1)
    if data is None:
        return "warn", "no data chunk"
    loops = smpl or cue
    if data > SOUNDDATA:
        return "warn", "data %d bytes > %d: streamed from disc at play time%s" % (data, SOUNDDATA, ", so it cannot loop" if loops else "")
    if cue and not smpl:
        return "warn", "PC 'cue ' loop with no 'smpl' chunk: plays once on the Gold engine"
    return None


CHECKS = {".bsp": check_bsp, ".mdl": check_mdl, ".spr": check_spr, ".wav": check_wav}


def report(root):
    kind, status, note = build_dc.classify_mod(root)
    findings, counts = [], {}
    for d, _, files in os.walk(root):
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext not in CHECKS:
                continue
            counts[ext] = counts.get(ext, 0) + 1
            p = os.path.join(d, f)
            with open(p, "rb") as fh:
                r = CHECKS[ext](fh.read())
            if r:
                findings.append({"file": os.path.relpath(p, root).replace("\\", "/"), "level": r[0], "issue": r[1]})
    return {"mod": os.path.basename(os.path.abspath(root)), "code": {"kind": kind, "status": status, "note": note},
            "files_checked": counts, "errors": sum(f["level"] == "error" for f in findings),
            "warnings": sum(f["level"] == "warn" for f in findings), "findings": findings}


def selftest():
    def wav(*chunks):
        body = b"WAVE" + b"".join(c + struct.pack("<I", len(d)) + d + b"\0" * (len(d) & 1) for c, d in chunks)
        return b"RIFF" + struct.pack("<I", len(body)) + body
    fmt = (b"fmt ", b"\0" * 16)
    assert check_wav(wav(fmt, (b"data", b"\0" * 100))) is None
    assert "plays once" in check_wav(wav(fmt, (b"data", b"\0" * 100), (b"cue ", b"\0" * 28)))[1]
    assert check_wav(wav(fmt, (b"data", b"\0" * 100), (b"smpl", b"\0" * 60))) is None
    assert "cannot loop" in check_wav(wav(fmt, (b"data", b"\0" * (SOUNDDATA + 2)), (b"cue ", b"\0" * 28)))[1]
    assert check_bsp(struct.pack("<i", 30) + b"\0" * 120) is None
    assert check_bsp(struct.pack("<i", 31) + b"\0" * 120)[0] == "error"
    assert check_mdl(b"IDST" + struct.pack("<i", 6))[0] == "error" and check_mdl(b"IDST" + struct.pack("<i", STUDIO)) is None
    assert "truncated" in check_mdl(b"IDST")[1] and "truncated" in check_spr(b"IDSP\x02")[1]
    assert check_spr(b"IDSP" + struct.pack("<i", SPRITE)) is None and check_spr(b"IDSP" + struct.pack("<i", 1))[0] == "error"
    with tempfile.TemporaryDirectory() as t:
        open(os.path.join(t, "liblist.gam"), "w").write('game "T"\ngamedll "..\\valve\\dlls\\hl.dll"\n')
        os.makedirs(os.path.join(t, "maps"))
        open(os.path.join(t, "maps", "a.bsp"), "wb").write(struct.pack("<i", 31) + b"\0" * 120)
        r = report(t)
        assert r["code"]["kind"] == "content" and r["errors"] == 1 and r["findings"][0]["file"] == "maps/a.bsp", r
    print("mod_report selftest: PASS")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    for a in sys.argv[1:]:
        if a != "--selftest":
            print(json.dumps(report(a), indent=1))
