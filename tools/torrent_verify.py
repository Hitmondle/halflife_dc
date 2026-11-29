#!/usr/bin/env python3
"""Verify one file of a multi-file .torrent against its SHA-1 piece hashes.
usage: torrent_verify.py <file.torrent> <data dir> <name in torrent>
Prints good/total pieces that lie entirely inside the named file."""
import hashlib, os, sys


def bdecode(b, i=0):
    c = b[i:i + 1]
    if c == b"i":
        j = b.index(b"e", i)
        return int(b[i + 1:j]), j + 1
    if c in (b"l", b"d"):
        out, i = ([] if c == b"l" else {}), i + 1
        while b[i:i + 1] != b"e":
            if isinstance(out, list):
                v, i = bdecode(b, i); out.append(v)
            else:
                k, i = bdecode(b, i); v, i = bdecode(b, i); out[k] = v
        return out, i + 1
    j = b.index(b":", i)
    n = int(b[i:j])
    return b[j + 1:j + 1 + n], j + 1 + n


t = bdecode(open(sys.argv[1], "rb").read())[0][b"info"]
plen, pieces = t[b"piece length"], t[b"pieces"]
off = 0
for f in t[b"files"]:
    name = b"/".join(f[b"path"]).decode()
    if name == sys.argv[3]:
        break
    off += f[b"length"]
else:
    sys.exit("not in torrent")
size = f[b"length"]
path = os.path.join(sys.argv[2], t[b"name"].decode(), sys.argv[3])
first = -(-off // plen)
good = total = 0
with open(path, "rb") as fh:
    p = first
    while (p + 1) * plen <= off + size:
        fh.seek(p * plen - off)
        total += 1
        good += hashlib.sha1(fh.read(plen)).digest() == pieces[p * 20:p * 20 + 20]
        p += 1
print("%d/%d full pieces good (piece %d KiB)" % (good, total, plen // 1024))
