# Claude's work: index

Everything Claude (Anthropic) contributed to this project, where it lives, and how far it is verified.
All branches use the `claude/` prefix and all PRs carry `[Claude]` in the title. Nothing here is merged into
`gold-2001` except this file. Evidence levels: STATIC < HOST < COMPILED < EMULATOR < HARDWARE (none reached hardware).

## Pull requests (all drafts)

| PR | Branch | What | Evidence |
|---|---|---|---|
| #11 | `claude/fix-agperf` → `antigravity/gold-perf-suite` | Fixes for Antigravity's #8 HLDC_PERF suite: Gold identity (stray `#define`), PowerVR VRAM byte-store hazard, exact math on physics/AI/hitbox paths, conservative culling, exact lighting | COMPILED, EMULATOR (tram ride renders; loads c0a0a 2.70 s vs 2.96 s Gold) |
| #12 | `claude/load-zones` | `HLDC_PROFILE` per-phase load/spike zones; `tools/mod_report.py` mod compatibility report. **First measurements in `docs/benchmark-results.md`:** world BSP and entity spawn dominate loads (0.8-1.3 s each); transition zip 0.14-0.37 s | COMPILED, HOST self-test, EMULATOR (c0a0-c0a0d measured) |
| #13 | `claude/sky-pvr` | `tools/sky_pvr.py`: PC sky TGA → prototype VQ PVR at mod staging, including faces inside the mod `.pak` | EMULATOR: USS Darkstar `dsintro` shows its own `mars2` sky (starfield), not the desert fallback |
| #14 | `claude/mod-wav-loops` | Mod builds loop PC `cue ` ambience, reject corrupt RIFF lengths | COMPILED (overlaps Codex #3). Runtime loop test pending: the Poke646 test map hits the decal crash below first |
| #15 | `claude/studio-stream` | Mod studio texture streaming (OpFor of1a1 memory). **Superseded by Antigravity #4** (reviewed: no defects) | COMPILED |
| #16 | `claude/gearbox-opfor-port` | WIP Opposing Force full-game port. **Fixed the SDK 2.x `edict_t.free` width bug (1460953): it broke `ServerActivate` for every SDK 2.x mod.** Status in `mods/gearbox/PORT.md` | COMPILED, EMULATOR (intro now progresses to credits; next blocker: Mnemo arena exhaustion) |
| #21 | `claude/mod-async-fallback` | Mod builds no longer abort with "unregistered sync handle" when a sound streams from a loose mod file (synchronous fallback; Gold unchanged) | COMPILED, Gold-identical, EMULATOR (Poke646 gets past it) |

## Reviews done

- Antigravity #8 (`gold-perf-suite`): defects found and fixed in #11. Table in `docs/optimisation-status.md` → "Review corrections".
- Antigravity #4 (`studio-stream-safety`), #5 (`kalisto-render-profile`): no defects; compile; Gold object-identical.
- Codex `pm-traceline`: no defects (board, 2026-12-01).

## Open bug found by Claude (pre-existing in `gold-2001`)

**The rebuilt engine crashes loading a prototype VMU save; the original prototype loads it fine.**
`ACCESS VIOLATION AT 0005BA7A, WRITE AT 031D67A4` → `_ParseSaveTables+0x13e` (`host_cmd.obj`), save "OFFICE COMPLEX 6/15".
Same result on the 29 Nov Gold profile disc and on #11. Likely cause: the reconstructed entity-table padding
(`host_cmd.c` writer ~2230 / reader ~2492, commit f7b7375) differs from the prototype's format, so later fields misalign and
`sv.lightstyles[light.index]` writes out of bounds. Next: compare with the prototype disassembly (RE/), and bounds-check
`light.index`, since VMU data is a trust boundary. Captures: `work\claude-boot-protoload\t200.0.png` (prototype OK),
`work\claude-boot-goldload\t200.0.png` (crash). Repository issues are disabled, so it is tracked here.

## Open bug found by Claude: mod decal crash (Poke646)

After #21, Poke646 `po_intro` crashes in `Draw_MiptexTexture` (`decals.obj`, access violation reading a wild palette
pointer). The mod's `decals.wad` is well formed (4 miptex lumps, sizes check out), so the cached lump pointer itself is bad
(memory pressure or eviction). Not yet diagnosed; a link to #21's fallback is not ruled out. Captures: `work\claude-boot-pk6`.
Codex has `codex/save-load-guard` in progress for the ParseSaveTables crash above.

## Findings every agent should know

- **Gold identity:** compare per-`.obj` non-debug sections (`tools/obj_sections_diff.py` on #15), never only the linked EXE.
  `__TIME__` COMDAT names reorder `.rdata`. SHCL output also depends on the source path length, the `--out` name length,
  `TEMP`, the set of headers in the include chain, and even an extra `#define` in `dreamcast_crt.h`. Build baseline and
  candidate under identical conditions.
- `build_dc.py --define` changes need `--clean`.
- Retail hardware: never `memcpy` into `DDSCAPS_VIDEOMEMORY` surfaces (PowerVR rejects byte stores; Flycast does not).
- `_SinCosA` compiles to inline `FSCA` (1/65536-turn quantisation). Keep it off any path the server, physics, AI or
  hitboxes use.
- Flycast: one instance at a time. Post a CLAIM on `E:\AgentTalk\AgentTalk1.txt` before launching and DONE after.
- SDK 2.x mod glue: the engine `qboolean` is `short` and the SDK `qboolean` is `int`. Shared structs must use the engine width (#16).
