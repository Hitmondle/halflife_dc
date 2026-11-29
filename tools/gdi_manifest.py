#!/usr/bin/env python3
"""Read-only ISO9660 walker for a Dreamcast GDI (raw 2352-byte tracks).

Lists every file in the high-density area with LBA, size and SHA-1, and can
extract single files. Never writes to the source image.

usage: gdi_manifest.py <disc.gdi> manifest <out.tsv>
       gdi_manifest.py <disc.gdi> extract <ISO/PATH> <outfile>
"""
import hashlib, os, struct, sys


class Gdi:
    def __init__(self, path):
        self.base = os.path.dirname(os.path.abspath(path))
        lines = [l.split() for l in open(path).read().splitlines()[1:] if l.strip()]
        self.tracks = []
        for t in lines:
            num, lba, ttype, ssize, fname = int(t[0]), int(t[1]), int(t[2]), int(t[3]), t[4]
            f = os.path.join(self.base, fname)
            n = os.path.getsize(f) // ssize
            self.tracks.append(dict(num=num, lba=lba, data=ttype == 4, ssize=ssize, path=f, n=n))
        self.handles = {}

    def sector(self, lba):
        for t in self.tracks:
            if t["data"] and t["lba"] <= lba < t["lba"] + t["n"]:
                h = self.handles.get(t["path"]) or open(t["path"], "rb")
                self.handles[t["path"]] = h
                h.seek((lba - t["lba"]) * t["ssize"] + (16 if t["ssize"] == 2352 else 0))
                return h.read(2048)
        raise ValueError("LBA %d not in any data track" % lba)

    def read(self, lba, size):
        out = bytearray()
        while len(out) < size:
            out += self.sector(lba)
            lba += 1
        return bytes(out[:size])


def walk(g, lba, size, prefix=""):
    data = g.read(lba, size)
    off = 0
    while off < len(data):
        rl = data[off]
        if rl == 0:
            off = (off // 2048 + 1) * 2048
            continue
        ext = struct.unpack_from("<I", data, off + 2)[0]
        ln = struct.unpack_from("<I", data, off + 10)[0]
        flags = data[off + 25]
        nl = data[off + 32]
        name = data[off + 33:off + 33 + nl]
        off += rl
        if name in (b"\x00", b"\x01"):
            continue
        name = name.decode("ascii", "replace").split(";")[0]
        path = prefix + name
        if flags & 2:
            yield from walk(g, ext, ln, path + "/")
        else:
            yield path, ext, ln


def root(g):
    hd = min(t["lba"] for t in g.tracks if t["data"] and t["lba"] >= 45000)
    pvd = g.sector(hd + 16)
    assert pvd[1:6] == b"CD001", "no ISO9660 PVD at LBA %d" % (hd + 16)
    rec = pvd[156:190]
    return struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]


def main():
    g = Gdi(sys.argv[1])
    files = sorted(walk(g, *root(g)), key=lambda x: x[1])
    if sys.argv[2] == "manifest":
        with open(sys.argv[3], "w", newline="\n") as o:
            o.write("path\tlba\tsize\tsha1\n")
            for p, lba, ln in files:
                h = hashlib.sha1()
                for i in range(0, ln, 1 << 20):
                    h.update(g.read(lba + i // 2048, min(1 << 20, ln - i)))
                o.write("%s\t%d\t%d\t%s\n" % (p, lba, ln, h.hexdigest()))
        print("%d files, %d bytes" % (len(files), sum(f[2] for f in files)))
    elif sys.argv[2] == "extract":
        want = sys.argv[3].upper()
        for p, lba, ln in files:
            if p.upper() == want:
                open(sys.argv[4], "wb").write(g.read(lba, ln))
                return
        sys.exit("not found: " + want)


if __name__ == "__main__":
    main()
