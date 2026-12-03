#!/usr/bin/env python3
"""Host regression for lt2_grid: grids decode within TOL, and the file layout matches Mod_TryLoadLt2Lighting.

Run with: python -I tools/test_lt2_grid.py
"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lt2_grid


def one_face_bsp(light):
    """v30 BSP with one 32x48-unit face (3x4 lightmap samples, one style) and one unlit face."""
    verts = struct.pack("<12f", 0, 0, 0, 32, 0, 0, 32, 48, 0, 0, 48, 0)
    edges = struct.pack("<8H", 0, 1, 1, 2, 2, 3, 3, 0)
    surfedges = struct.pack("<4i", 0, 1, 2, 3)
    texinfo = struct.pack("<8fii", 1, 0, 0, 0, 0, 1, 0, 0, 0, 0)
    faces = struct.pack("<hhihh4Bi", 0, 0, 0, 4, 0, 0, 255, 255, 255, 0) + \
        struct.pack("<hhihh4Bi", 0, 0, 0, 4, 0, 255, 255, 255, 255, -1)
    lumps = {3: verts, 6: texinfo, 7: faces, 8: light, 12: edges, 13: surfedges}
    body, table, ofs = b"", [], 4 + 15 * 8
    for i in range(15):
        d = lumps.get(i, b"")
        table.append((ofs + len(body), len(d)))
        body += d
    return struct.pack("<i", 30) + b"".join(struct.pack("<ii", *t) for t in table) + body


class Lt2GridTests(unittest.TestCase):
    def test_selftest(self):
        lt2_grid.selftest()

    def test_file_layout(self):
        light = bytes(v for k in range(12) for v in (k * 20, 100, 200 - k * 10))
        out = lt2_grid.build(one_face_bsp(light))
        self.assertEqual(out[:4], b"LT2a")
        size, count = struct.unpack_from("<ii", out, 4)
        self.assertEqual(count, 2)
        data = out[12:12 + size]
        offsets = struct.unpack_from("<2i", out, 12 + ((size + 3) & ~3))
        self.assertEqual(offsets, (0, -1))
        dec = lt2_grid.decode_face(data, 3, 4)
        orig = [tuple(light[3 * k:3 * k + 3]) for k in range(12)]
        self.assertLessEqual(max(abs(a - b) for p, q in zip(dec, orig) for a, b in zip(p, q)), lt2_grid.TOL)

    def test_unlit_or_foreign(self):
        self.assertIsNone(lt2_grid.build(struct.pack("<i", 29) + bytes(200)))
        self.assertIsNone(lt2_grid.build(one_face_bsp(b"")))


if __name__ == "__main__":
    unittest.main()
