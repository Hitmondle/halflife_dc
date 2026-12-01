#!/usr/bin/env python3
"""Convert a single-track raw .mdf (2352 or 2448-byte sectors, Mode 1 or Mode 2 Form 1) to a 2048-byte ISO.
usage: mdf2iso.py <in.mdf> <out.iso>"""
import os, sys

src, dst = sys.argv[1], sys.argv[2]
size = os.path.getsize(src)
sect = next((s for s in (2448, 2352, 2048) if size % s == 0), None)
if sect is None:
    sys.exit("unknown sector size for %d bytes" % size)
with open(src, "rb") as f:
    head = f.read(sect)
sync = head[:12] == b"\x00\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\x00"
mode = head[15] if sync else 0
off = 0 if not sync else (16 if mode == 1 else 24)
n = size // sect
with open(src, "rb") as f, open(dst, "wb") as o:
    for _ in range(n):
        o.write(f.read(sect)[off:off + 2048])
print("sector=%d mode=%d sectors=%d -> %s" % (sect, mode, n, dst))
