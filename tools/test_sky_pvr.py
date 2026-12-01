#!/usr/bin/env python3
"""Focused host regression for TGA descriptor origin normalization.

Run with: python -I tools/test_sky_pvr.py
"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sky_pvr


class TgaOriginTests(unittest.TestCase):
    def make_tga(self, descriptor):
        # Canonical top-left image with distinct corners so either axis flip is visible.
        expected = (
            ((255, 0, 0), (0, 255, 0)),
            ((0, 0, 255), (255, 255, 255)),
        )
        file_rows = expected if descriptor & 0x20 else expected[::-1]
        pixels = bytearray()
        for row in file_rows:
            file_row = row[::-1] if descriptor & 0x10 else row
            for red, green, blue in file_row:
                pixels.extend((blue, green, red))

        header = bytearray(18)
        header[2] = 2  # uncompressed true-colour
        struct.pack_into("<HHBB", header, 12, 2, 2, 24, descriptor)
        return bytes(header + pixels), expected

    def test_all_four_origin_combinations_normalize_to_top_left(self):
        for descriptor in (0x00, 0x10, 0x20, 0x30):
            with self.subTest(descriptor=descriptor):
                data, expected = self.make_tga(descriptor)
                width, height, rows = sky_pvr.read_tga(data)
                self.assertEqual((width, height), (2, 2))
                self.assertEqual(tuple(tuple(row) for row in rows), expected)


if __name__ == "__main__":
    unittest.main()
