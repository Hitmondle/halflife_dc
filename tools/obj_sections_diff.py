#!/usr/bin/env python3
"""Compare code/data sections of every .obj in two build trees (debug sections ignored).

usage: python -I tools/obj_sections_diff.py <objdirA> <objdirB>
Use this, not the linked EXE, for Gold identity: __TIME__ string COMDAT names change every build and
can reorder .rdata, which moves address literals in the linked .text without any code change.
"""
import sys, struct, os, hashlib
def text(p):
    b = open(p, 'rb').read()
    n = struct.unpack_from('<H', b, 2)[0]; opt = struct.unpack_from('<H', b, 16)[0]
    h = hashlib.sha256()
    for i in range(n):
        o = 20 + opt + 40 * i
        name, vs, va, rs, rp = struct.unpack_from('<8sIIII', b, o)
        if name.startswith(b'.text') or name.startswith(b'.rdata') or name.startswith(b'.data'):
            h.update(name + b[rp:rp + rs])
    return h.hexdigest()
a, b = sys.argv[1], sys.argv[2]
for root, _, fs in os.walk(a):
    for f in fs:
        if f.endswith('.obj'):
            pa = os.path.join(root, f); pb = os.path.join(b, os.path.relpath(pa, a))
            if os.path.exists(pb) and text(pa) != text(pb): print(os.path.relpath(pa, a))
