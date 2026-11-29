#!/usr/bin/env python3
"""Map a crash address (as printed on the Dreamcast fatal screen) to a function via the linker .map.
usage: addr2func.py <halflife_dc.map> <hex addr> [<hex addr> ...]"""
import re, sys

syms = []
for line in open(sys.argv[1], encoding="latin-1"):
    m = re.match(r"\s*[0-9a-f]{4}:[0-9a-f]{8}\s+(\S+)\s+([0-9a-f]{8})\s+[f ]\s*(\S+)", line, re.I)
    if m:
        syms.append((int(m.group(2), 16), m.group(1), m.group(3)))
syms.sort()
for a in sys.argv[2:]:
    addr = int(a, 16)
    best = None
    for s in syms:
        if s[0] > addr:
            break
        best = s
    print("%08x  %s+0x%x  (%s)" % (addr, best[1], addr - best[0], best[2]) if best else "%08x  ?" % addr)
