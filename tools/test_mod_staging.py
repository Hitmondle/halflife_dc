"""Host-only disc staging regression tests. Run python -I tools/test_mod_staging.py."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_dc import stage_mod


def write_pak(path, entries):
    payload = bytearray()
    directory = bytearray()
    for name, data in entries.items():
        directory.extend(struct.pack("<56sii", name.encode(), 12 + len(payload), len(data)))
        payload.extend(data)
    path.write_bytes(struct.pack("<4sii", b"PACK", 12 + len(payload), len(directory)) + payload + directory)


def map_data():
    entities = b'{"wad" "C:\\valve\\floor.wad"}\n{"message" "ambience/fan.wav"}\0'
    offset = 4 + 15 * 8
    return struct.pack("<iii", 30, offset, len(entities)) + bytes(offset - 12) + entities


class ModStaging(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "mod"
        self.root.mkdir()
        self.pc = Path(temp.name) / "valve"
        self.pc.mkdir()
        self.stage = Path(temp.name) / "stage"
        write_pak(self.pc / "pak0.pak", {"floor.wad": b"pc floor", "sound/ambience/fan.wav": b"pc sound"})

    def build(self):
        return stage_mod({"data": str(self.root), "name": "DEMO", "kind": "content"}, self.stage, self.pc, set())

    def test_packed_mod_textures_keep_priority(self):
        pak = self.root / "pak0.pak"
        write_pak(pak, {"maps/demo.bsp": map_data(), "floor.wad": b"mod floor"})
        self.assertEqual(self.build(), pak.stat().st_size + len(b"pc sound"))
        out = self.stage / "DEMO"
        self.assertFalse((out / "FLOOR.WAD").exists())
        self.assertEqual((out / "PAK0.PAK").read_bytes(), pak.read_bytes())
        self.assertEqual((out / "SOUND/AMBIENCE/FAN.WAV").read_bytes(), b"pc sound")

    def test_map_lookup_prefers_later_pack_then_loose_file(self):
        # Keep the entity lump the same size while changing its dependencies.
        empty_map = map_data().replace(b".wav", b".txt").replace(b'"wad"', b'"xyz"')
        write_pak(self.root / "PAK0.PAK", {"maps/demo.bsp": map_data()})
        write_pak(self.root / "PAK1.PAK", {"maps/demo.bsp": empty_map})
        self.build()
        out = self.stage / "DEMO"
        self.assertFalse((out / "FLOOR.WAD").exists())
        self.assertFalse((out / "SOUND").exists())
        (self.root / "maps").mkdir()
        (self.root / "maps/demo.bsp").write_bytes(map_data())
        self.build()
        self.assertEqual((out / "FLOOR.WAD").read_bytes(), b"pc floor")
        self.assertEqual((out / "SOUND/AMBIENCE/FAN.WAV").read_bytes(), b"pc sound")

    def test_only_searchable_files_satisfy_map_dependencies(self):
        (self.root / "MAPS").mkdir()
        (self.root / "MAPS/DEMO.BSP").write_bytes(map_data())
        (self.root / "MAPS/FLOOR.WAD").write_bytes(b"unrelated")
        write_pak(self.root / "PAK2.PAK", {"sound/ambience/fan.wav": b"unmounted"})
        self.build()
        out = self.stage / "DEMO"
        self.assertEqual((out / "FLOOR.WAD").read_bytes(), b"pc floor")
        self.assertEqual((out / "SOUND/AMBIENCE/FAN.WAV").read_bytes(), b"pc sound")


if __name__ == "__main__":
    unittest.main()
