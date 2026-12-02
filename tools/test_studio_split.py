#!/usr/bin/env python3
"""Host regression for studio_split: a split model must decode identically to the original.

Run with: python -I tools/test_studio_split.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio_split


class StudioSplitTests(unittest.TestCase):
    def test_synthetic_model_round_trips(self):
        self.assertTrue(studio_split.selftest())

    def test_small_or_foreign_data_is_left_alone(self):
        self.assertIsNone(studio_split.split(b"IDPO" + bytes(300), "models/x.mdl"))
        saved = studio_split.MIN_ANIM_BYTES
        studio_split.MIN_ANIM_BYTES = 1 << 30                    # model under the threshold
        try:
            self.assertIsNone(studio_split.split(studio_split._synthetic(), "models/t.mdl"))
        finally:
            studio_split.MIN_ANIM_BYTES = saved


if __name__ == "__main__":
    unittest.main()
