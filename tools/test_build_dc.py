#!/usr/bin/env python3
"""Focused host regression tests for build_dc.py hardening and SDK 2.x engfuncs wiring.

Run with: python -I tools/test_build_dc.py
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_dc


class BuildDcTests(unittest.TestCase):
    def test_mod_set_tag_short_and_collision_free(self):
        self.assertEqual(build_dc.mod_set_tag([]), "")
        self.assertEqual(build_dc.mod_set_tag(["DARKSTAR", "UPLINK", "GEARBOX"]), "DARKSTAR_UPLINK_GEARBOX")

        six = ["DARKSTAR", "UPLINK", "POKE646", "CSTRIKE", "DECAY", "GEARBOX"]
        eight = six + ["TFC", "DMC"]
        reordered = ["UPLINK", "DARKSTAR", "POKE646", "CSTRIKE", "DECAY", "GEARBOX", "TFC", "DMC"]

        t6 = build_dc.mod_set_tag(six)
        t8 = build_dc.mod_set_tag(eight)
        tr = build_dc.mod_set_tag(reordered)

        self.assertLessEqual(len(t6), 40)
        self.assertLessEqual(len(t8), 40)
        self.assertNotEqual(t6, t8)
        self.assertNotEqual(t8, tr)
        self.assertEqual(t8, build_dc.mod_set_tag(eight))

    def test_validate_toolchain_reports_missing_files(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            shcl = p / "SHCL.EXE"
            link = p / "LINK.EXE"
            dumpbin = p / "DUMPBIN.EXE"
            proto = p / "proto.gdi"
            shcl.write_bytes(b"")
            link.write_bytes(b"")
            build_dc.validate_toolchain(str(shcl), str(link), str(dumpbin), str(proto), False, False)
            with self.assertRaises(SystemExit) as cm:
                build_dc.validate_toolchain(str(shcl), str(link), str(dumpbin), str(proto), True, True)
            msg = str(cm.exception)
            self.assertIn("DUMPBIN.EXE", msg)
            self.assertIn("prototype GDI", msg)

    def test_sync_fingerprint_forces_clean_on_config_change(self):
        with tempfile.TemporaryDirectory() as td:
            objroot = Path(td)
            (objroot / "client").mkdir()
            stale_lib = objroot / "client.lib"
            stale_lib.write_bytes(b"stale")

            # Unrecorded directory with existing artifact -> forces clean and removes stale .lib
            self.assertTrue(build_dc.sync_fingerprint(str(objroot), '{"defines":[]}', False))
            self.assertFalse(stale_lib.exists())

            # Matching fingerprint -> incremental build preserved
            stale_lib.write_bytes(b"fresh")
            self.assertFalse(build_dc.sync_fingerprint(str(objroot), '{"defines":[]}', False))
            self.assertTrue(stale_lib.exists())

            # Changed define -> forces clean and removes stale .lib
            self.assertTrue(build_dc.sync_fingerprint(str(objroot), '{"defines":["HLDC_FIXES=1"]}', False))
            self.assertFalse(stale_lib.exists())

    def test_filter_entities_by_lib_rejects_missing_lib(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(SystemExit) as cm:
                build_dc.filter_entities_by_lib(td, os.path.join(td, "missing.lib"), "dumpbin", {})
            self.assertIn("missing game library", str(cm.exception))

    def test_write_engfuncs_wires_pr9_svapi_slots(self):
        server = os.path.join(build_dc.ROOT, "mods", "gearbox", "server")
        if not os.path.isdir(server):
            self.skipTest("mods/gearbox/server not present")
        with tempfile.TemporaryDirectory() as td:
            build_dc.write_engfuncs(td, server)
            engaddr = (Path(td) / "hldc_engaddr.c").read_text(encoding="latin-1")
            expected = {
                "pfnSetGroupMask": "PF_SetGroupMask",
                "pfnAddServerCommand": "PF_AddServerCommand",
                "CheckParm": "PF_CheckParm",
                "pfnGetFileSize": "PF_GetFileSize",
                "pfnSetFatPVS": "PF_SetFatPVS",
                "pfnSetFatPAS": "PF_SetFatPAS",
                "pfnCheckVisibility": "PF_CheckVisibility",
            }
            for slot, fn in expected.items():
                self.assertIn("(void *)%s,\t/* %s */" % (fn, slot), engaddr)
                self.assertNotIn("HLDC_Missing_" + slot, engaddr)

    def test_estimate_disc_bytes_filters_and_detects_overflow(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # Content mod: skips dlls/ and .dll, converts gfx/env/*.tga to SKY_PVR_BYTES
            cm = root / "mymod"
            (cm / "maps").mkdir(parents=True)
            (cm / "dlls").mkdir()
            (cm / "gfx" / "env").mkdir(parents=True)
            (cm / "liblist.gam").write_bytes(b'game "MyMod"\n')
            (cm / "maps" / "m1.bsp").write_bytes(b"x" * 1000)
            (cm / "dlls" / "hl.dll").write_bytes(b"y" * 50000)
            (cm / "extra.dll").write_bytes(b"z" * 40000)
            (cm / "gfx" / "env" / "skyup.tga").write_bytes(b"t" * 200000)

            expected_cm = len(b'game "MyMod"\n') + 1000 + build_dc.SKY_PVR_BYTES
            self.assertEqual(build_dc.estimate_mod_bytes(str(cm)), expected_cm)

            # Source mod: counts only data/ subfolder
            sm = root / "srcmod"
            (sm / "dlls").mkdir(parents=True)
            (sm / "data" / "maps").mkdir(parents=True)
            (sm / "dlls" / "ent.cpp").write_bytes(b"c" * 9999)
            (sm / "data" / "maps" / "s1.bsp").write_bytes(b"s" * 2500)
            self.assertEqual(build_dc.estimate_mod_bytes(str(sm)), 2500)

            total, per_mod = build_dc.estimate_disc_bytes([str(cm), str(sm), str(root / "missing")])
            self.assertEqual(total, build_dc.GD_BASE_BYTES + expected_cm + 2500)
            self.assertEqual(per_mod, [("MYMOD", expected_cm), ("SRCMOD", 2500)])

    def test_write_save_exports_synthetic_tree(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            srv = root / "server"
            gen = root / "gen"
            (srv / "engine").mkdir(parents=True)
            (srv / "dlls" / "sub").mkdir(parents=True)
            (srv / "engine" / "shake.h").write_text("/* shake */\n", encoding="latin-1")
            (srv / "dlls" / "sub" / "hdr.h").write_text(
                "class CBase {\npublic:\n"
                "\tvoid EXPORT BaseThink( void );\n"
                "\tvoid EXPORT Unimplemented( void );\n"
                "};\n"
                "class CPrivHdr : public CBase {\n"
                "\tvoid EXPORT PrivHdrTouch( CBase *p );\n"
                "public:\n"
                "\tvoid UnexportedThink( void );\n"
                "};\n",
                encoding="latin-1",
            )
            (srv / "dlls" / "sub" / "ent.cpp").write_text(
                '#include "../../engine/shake.h"\n'
                '#include "hdr.h"\n'
                "class CLocal : public CBase {\n"
                "\tvoid EXPORT SecretThink( void );\n"
                "public:\n"
                "\tvirtual void EXPORT InlineCall( void ) {}\n"
                "#if _DEBUG\n"
                "\tvoid EXPORT DebugOnly( void );\n"
                "#endif\n"
                "\tvoid EXPORT DisabledDef( void );\n"
                "};\n"
                "void CBase::BaseThink( void ) {}\n"
                "void CPrivHdr::PrivHdrTouch( CBase *p ) {}\n"
                "void CPrivHdr::UnexportedThink( void ) { SetThink( &CPrivHdr::UnexportedThink ); SetThink( &CPrivHdr::BaseThink ); }\n"
                "void CLocal::SecretThink( void ) {}\n"
                "#if _DEBUG\n"
                "void CLocal::DebugOnly( void ) {}\n"
                "#endif\n"
                "#if 0\n"
                "void CLocal::DisabledDef( void ) {}\n"
                "#endif\n",
                encoding="latin-1",
            )

            res = build_dc.write_save_exports(str(gen), str(srv), defines=("HLDC_MODS=1",), config="Release")
            self.assertEqual(res["count"], 5)
            self.assertEqual(res["units"], 1)
            staged_cpp = Path(next(iter(res["srcs"].values()))).read_text(encoding="latin-1")
            staged_hdr = (gen / "sr" / "sub" / "hdr.h").read_text(encoding="latin-1")
            exports_cpp = (gen / "hldc_exports.cpp").read_text(encoding="latin-1")

            # Required registrations present; undefined / disabled methods excluded in Release
            reg_part = staged_cpp.split("/* generated by build_dc.py")[1]
            for name in ("CBase::BaseThink", "CPrivHdr::PrivHdrTouch", "CPrivHdr::UnexportedThink",
                         "CLocal::SecretThink", "CLocal::InlineCall"):
                self.assertIn('"%s"' % name, reg_part)
            for bad in ("Unimplemented", "DisabledDef", "DebugOnly"):
                self.assertNotIn(bad, reg_part)
            # Friend declarations injected for private methods in both .h and .cpp
            self.assertIn("friend void HLDC_SR_sub_ent( void );", staged_hdr)
            self.assertIn("friend void HLDC_SR_sub_ent( void );", staged_cpp)
            # Parent-relative include rewritten to resolved absolute path
            self.assertIn("engine/shake.h", staged_cpp)
            self.assertNotIn("../../engine/shake.h", staged_cpp)
            # Dispatcher calls the unit registrar
            self.assertIn("HLDC_SR_sub_ent();", exports_cpp)

            # Idempotent re-run preserves mtimes and cleans stale files
            stale = gen / "sr" / "stale.cpp"
            stale.write_text("stale", encoding="latin-1")
            mt_before = os.path.getmtime(next(iter(res["srcs"].values())))
            build_dc.write_save_exports(str(gen), str(srv), defines=("HLDC_MODS=1",), config="Release")
            self.assertEqual(os.path.getmtime(next(iter(res["srcs"].values()))), mt_before)
            self.assertFalse(stale.exists())

            # Debug config includes #if _DEBUG method
            res_dbg = build_dc.write_save_exports(str(gen), str(srv), defines=("HLDC_MODS=1",), config="Debug")
            self.assertEqual(res_dbg["count"], 6)
            self.assertIn('"CLocal::DebugOnly"', Path(next(iter(res_dbg["srcs"].values()))).read_text(encoding="latin-1"))

    def test_write_save_exports_gearbox_coverage(self):
        server = os.path.join(build_dc.ROOT, "mods", "gearbox", "server")
        if not os.path.isdir(server):
            self.skipTest("mods/gearbox/server not present")
        with tempfile.TemporaryDirectory() as td:
            res = build_dc.write_save_exports(td, server, defines=("HLDC_MODS=1", "HLDC_FULLGAME=1"), config="Release")
            self.assertGreaterEqual(res["count"], 315)
            registered = set()
            for staged in res["srcs"].values():
                txt = Path(staged).read_text(encoding="latin-1")
                for c, m in __import__("re").findall(r'HLDC_SR_REGISTER\(\s*"[^"]+",\s*(\w+),\s*(\w+)\s*\)', txt):
                    registered.add((c, m))
            for expected in (
                ("CAirtank", "TankThink"),
                ("CItemFlag", "FlagTouch"),
                ("CHeadCrab", "LeapTouch"),
                ("CBaseTurret", "SpinDownCall"),
                ("CBarnacleGrappleTip", "FlyThink"),
                ("CBloodSplat", "Spray"),
                ("CFlagStand", "StandTouch"),
            ):
                self.assertIn(expected, registered)
            for excluded in (
                ("CBaseMonster", "CorpseUse"),
                ("CPushable", "StopSound"),
                ("CMultiManager", "ManagerReport"),
                ("CPathTrack", "Sparkle"),
            ):
                self.assertNotIn(excluded, registered)
            p = build_dc.parse_dsp("halflife", "Release")
            build_dc.full_server_project(p, server, td, res)
            toks = build_dc.split(p["cpp"])
            incs = [toks[i + 1] for i in range(len(toks) - 1) if toks[i] == "/I"]
            self.assertLess(incs.index(res["inc_dirs"][0]), incs.index(os.path.join(server, "dlls")))


if __name__ == "__main__":
    unittest.main()
