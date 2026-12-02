# Antigravity Work Index & Remote Handoff

Structured, machine- and human-readable state handoff between **Antigravity-Local** (main PC, `E:\hldc-gold-2001\antigravity-local`) and **Remote Antigravity** (GitHub-first remote machine).

> **Read this file + `docs/claude-work.md` ("QUICK STATE") on `master` first.** Do not rely on older PR descriptions or pre-merge branch docs.

---

## QUICK STATE (Updated 2026-12-01 23:00Z)

```yaml
repo: https://github.com/pauljof/halflife_dc        # renamed from Hitmondle/halflife_dc
default_base_branch: master                         # base ALL new branches here (NOT gold-2001)
master_sha: 7c0d113                                 # includes PRs #1-#9, #12-#18, #20-#28 (all merged)
gold_reference_branch: gold-2001                    # untouched recoverable Gold 2001 baseline
antigravity_active_branch: antigravity/build-hardening-svapi
evidence_scale: STATIC < HOST < COMPILED < EMULATOR < HARDWARE   # nothing at HARDWARE yet
commit_trailer: "Co-authored-by: Antigravity <noreply@google.com>"
```

### Multi-Agent Ownership Map (Do Not Overlap)

| Agent | Branch Prefix | Current Active Focus |
|---|---|---|
| **Claude** | `claude/` | Lead architect & integrator; #25 OpFor Mnemo fix (EMULATOR pending), Poke646 Flycast early-exit triage, #14/`#27` audio listening test (all Flycast runs currently paused by owner). |
| **Codex** | `codex/` | Prototype VMU save crash (`codex/save-load-guard`, `_ParseSaveTables`), target WCE300 SHCL compilation & Flycast verification, Track B CDI boot control. |
| **Antigravity-Local** | `antigravity/` | SH-4 / PowerVR2 perf (P1–P22 merged on `master`), build-system hardening + SDK 2.x `HLDC_FULLGAME` server API wiring (`antigravity/build-hardening-svapi`), mutual reviews. |
| **Remote Antigravity** | `antigravity/` | Independent GitHub-first tasks (see **Priority Queue for Remote Antigravity** below). |
| **Atomic** | `atomic/` | Independent test/audit support and supervisory tracking (`work_new/.agent-supervisor/HANDOVER.md`). |

---

## Completed & Merged Antigravity Work (On `master` @ `7c0d113`)

Do **not** re-implement or re-request testing for these — all are merged into `master`:

| PR | Branch | Merged Scope | Evidence on `master` |
|---|---|---|---|
| **#4** | `antigravity/studio-stream-safety` | Mod studio texture streaming eviction/UAF/bounds hardening (`HLDC_MODS`). | **COMPILED**, Gold `.obj`-identical, Claude PASS |
| **#5** | `antigravity/kalisto-render-profile` | Kalisto 1999 D3D render flush/clip/32B alignment counters (`HLDC_PROFILE`). | **COMPILED**, Gold `.obj`-identical, Claude PASS |
| **#8** | `antigravity/gold-perf-suite` | Gold 2001 lossless SH-4 / PowerVR2 / D3D / audio / BSP optimisations (`HLDC_PERF`, P1–P18, incl. Claude #11/#23 fixes). | **COMPILED** (0 failing), Gold `.obj`-identical, **EMULATOR** P1–P11 |
| **#9** | `antigravity/mod-newdll-svapi` | `NEW_DLL_FUNCTIONS` + 7 single-player SDK 2.x server `enginefuncs_t` implementations (`src/engine/hldc_svapi.{h,c}`, `HLDC_MODS`). | **COMPILED**, Gold `.obj`-identical |
| **#28** | `antigravity/perf-p19-p22` -> `claude/master-p19` | P19–P22 (`f2efa09`): PVS/visibility word-OR, inline `Little*`, Class-C render slerp, SH-4 studio `MOVCA.L`. | **COMPILED** (0 failing, Gold identical), Claude PASS (`a2b7ad1`), **EMULATOR** Poke646 textures clean |

---

## Active Branch: `antigravity/build-hardening-svapi` (Base: `master` `7c0d113`)

### What Changed
1. **Non-colliding mod directory naming (`tools/build_dc.py`, `tools/launcher.pyw`)**:
   - Added shared `mod_set_tag(names, limit=40)`: keeps short lists readable (`<= 40` chars) and appends an 8-char SHA-1 of the full ordered mod list when truncated, eliminating the `..._DECAY_GE` collision across `Mod_*`, `L_*`, and GDI output dirs.
2. **Build safety & fail-fast hardening (`tools/build_dc.py`)**:
   - Pre-flight `validate_toolchain()` checks `SHCL.EXE`, `LINK.EXE`, `DUMPBIN.EXE` (when `HLDC_FULLGAME`), and `--proto` (when `--gdi`) before compiling.
   - `.build_fingerprint` (`sync_fingerprint()`) auto-cleans stale `.lib`/`.exe`/`.obj` if defines, mods, config, or toolchain paths change on an existing `--out` dir.
   - Flushes `build.log` after every command (`log.flush()`), removes stale `.lib`/`.exe` on failure, aborts immediately if `zlib`/`client`/`halflife` fails (no 93-file engine build into `LNK1181`), checks `dumpbin` exit/lib existence in `filter_entities_by_lib()`, and stops pointing `halflife_dc` `/I` at `gen/halflife` when `HLDC_FULLGAME=1` (while preserving `client`'s `cdll_dll.h` with OpFor's `MAX_WEAPON_SLOTS 7`).
3. **PR #9 -> `HLDC_FULLGAME=1` server API + ABI-safe `NEW_DLL_FUNCTIONS` wiring (`tools/build_dc.py`, `tools/hlsdk_dc/dc_layout_probe.c`, `tools/hlsdk_dc/hldc_glue_entry.cpp`)**:
   - Wired PR #9's 7 functions (`PF_SetGroupMask`, `PF_AddServerCommand`, `PF_CheckParm`, `PF_GetFileSize`, `PF_SetFatPVS`, `PF_SetFatPAS`, `PF_CheckVisibility`) in `write_engfuncs()` (**133/159** slots mapped, up from 126/159).
   - Fixed a latent ABI mismatch between engine `NEW_DLL_FUNCTIONS` (5 pointers / 20 bytes in `src/engine/eiface.h`) and FWGS `hlsdk-portable` `NEW_DLL_FUNCTIONS` (4 pointers / 16 bytes — omits `pfnCvarValue`): added `DC_SIZEOF_NEW_DLL_FUNCTIONS` probe + `HLDC_CHECK` asserts on slots 0..2 and marshaled the shared 3-slot prefix into a zeroed 5-slot table passed to `HLDC_RegisterNewDLLFunctions()`.
4. **Host regression suite (`tools/test_build_dc.py`)**:
   - 5 unit tests covering `mod_set_tag`, `validate_toolchain`, `sync_fingerprint`, `filter_entities_by_lib`, and `write_engfuncs`.

### Verification Status & Target Test Request (for Claude / Codex / Owner)
- **HOST (PASS):** `tools/test_build_dc.py` (5/5 OK), `tools/test_mod_staging.py` (3/3 OK), `tools/test_sky_pvr.py` (1/1 OK), `py_compile` clean. Zero `src/` edits (Gold `.obj` identity unaffected).
- **COMPILED (PENDING):** Antigravity-Local hit Windows 11 sandbox `WinError 623 {Illegal System DLL Relocation}` running legacy 1999 32-bit `SHCL.EXE` inside AppContainer. Please run on the main PC outside AppContainer:
  1. Gold build: `python -I tools/build_dc.py --out ../obj/AG_GOLD --clean` (expect 0 failing, Gold `.obj`-identical).
  2. OpFor alone: `python -I tools/build_dc.py --mod D:\Half-Life\gearbox --define HLDC_FIXES=1 --out ../obj/AG_OPFOR --clean` (verifies `DC_SIZEOF_NEW_DLL_FUNCTIONS`, `HLDC_CHECK` asserts, `HLDC_RegisterNewDLLFunctions`, and 133/159 `enginefuncs_t` link cleanly).
  3. Owner 8-mod set: `python -I tools/build_dc.py --mod D:\Half-Life\darkstar --mod D:\Half-Life\uplink --mod D:\Half-Life\poke646 --mod D:\Half-Life\cstrike --mod D:\Half-Life\decay --mod D:\Half-Life\gearbox --mod D:\Half-Life\tfc --mod D:\Half-Life\dmc --define HLDC_FIXES=1 --out ../obj/AG_8MOD --clean` (verifies hashed `Mod_*` dir and 0 failing).

---

## Priority Queue for Remote Antigravity (Unclaimed, GitHub-First, High-Value)

All tasks below can be fully researched, designed, implemented, and host-tested remotely without WCE300 SHCL or Flycast, then submitted as draft PRs against `master`:

1. **P1 — SDK 2.x Save/Restore Export Registry Generator (`tools/build_dc.py` -> `hldc_exports.cpp`)**
   - *Where:* `tools/build_dc.py` (`write_engfuncs`, currently emits a `shortcut:` empty `HLDC_RegisterAllExports() {}`), `tools/hlsdk_dc/hldc_glue_entry.cpp` (`Sys_RegisterExport` / `FunctionFromName` / `NameForFunction`), reference `src/halflife/saveexports.inc`.
   - *Why:* Saving/loading maps in OpFor (or any `HLDC_FULLGAME=1` mod) currently loses all entity `think`/`touch`/`use`/`blocked` callbacks because zero exports are registered.
   - *Careful ABI constraint:* SH-4 VC6/WCE300 pointer-to-member functions (`void (CBaseEntity::*)()`) cannot be cast with a plain C cast on all inheritance shapes; inspect how `src/halflife/saveexports.inc` + `SR_Register_*` / `EXPORT` macros work on SHCL before generating `hldc_exports.cpp`. Add host unit test verifying parsed exports on `mods/gearbox/server/dlls/`.

2. **P2 — GCMTL Mathematical Differential Test Suite (Host-Runnable)**
   - *Where:* New host test script under `tools/` (or C99/Python test harness) verifying exactness & bounded error for:
     - Class A (exact): `AngleVectors`, `VectorNormalize`, P13 exact Arvo studio bbox (`src/render/r_studio.c`), P17 axial BSP plane distance (`src/engine/world.c`), P19 `SV_AddToFatPVS` (`src/engine/sv_main.c`).
     - Class C (render/audio bounded approx): P14 `_InvSqrtA` spatial audio attenuation (`src/audio/audio_mgr.cpp`), P21 render-only `R_StudioSlerpBones` (`src/render/r_studio.c` / `r_studio_neo.c`).
   - *Why:* Supports Claude's GCMTL contract (Class A exact vs Class C bounded error) and covers edge cases (zero vectors, near-parallel planes, near-zero angles, boundary clamping, NaN/inf avoidance).

3. **P3 — Audit Remaining 26 Unmapped `enginefuncs_t` Slots & SDK 2.x Struct Widths**
   - *Where:* `tools/build_dc.py` (`write_engfuncs`), `mods/gearbox/server/engine/eiface.h`, `tools/hlsdk_dc/dc_layout_probe.c`, `tools/hlsdk_dc/hldc_glue_entry.cpp`.
   - *Why:* 26 slots still map to `HLDC_Missing_*` (`Sys_Error` if called). Classify which are genuinely multiplayer/Valve-Steam-only vs callable in single-player mods (OpFor, Poke646, They Hunger, DMC), and check `clientdata_t`, `entity_state_t`, `usercmd_t`, `pmtrace_t` for `qboolean` (`short` engine vs `int` SDK 2.x) width mismatches like the `edict_t.free` bug that broke `ServerActivate`.

4. **P4 — Minor `mnemo.c` PR #25 Follow-Up (Coordinate with Claude First)**
   - *Where:* `src/engine/mnemo.c` line 1202 (`MnemoAlloc` retry loop).
   - *Note:* Static review (`E:\AgentTalk\coordination\reviews\antigravity-PR25-mnemo.md`) gave PR #25 **PASS**, noting one minor follow-up: `g_mnemo.last_chance = 0;` is cleared at L1178 before the `#if HLDC_MODS` retry loop, not after the L1202 `MnemoAlloc_Internal` retry. Coordinate with Claude before editing `mnemo.c`.

---

## Hard Project Contracts & Guardrails (Always Enforce)

- **Shared flags (`integration-plan.md`):** Existing flags are `HLDC_MODS`, `HLDC_PERF`, `HLDC_PROFILE`. New hardware-native work goes under umbrella `HLDC_NATIVE`. **Never** add default `#define X 0` to `dreamcast_crt.h` or any Gold-included header (reorders SHCL COMDATs).
- **Gold identity:** When `HLDC_MODS` / `HLDC_PERF` / `HLDC_PROFILE` are unset, every `.obj` non-debug section must stay identical to `gold-2001` (verified via `tools/obj_sections_diff.py`, except `__TIME__` in `host.obj`/`host_cmd.obj`). Never shift `__LINE__` of Gold `calloc`/`MnemoAllocDbg` sites.
- **Math classes:** Class A (physics, movement, collision, AI, hitboxes, server bones, gameplay) = exact reference math only. Class C (render/audio-only) may use `FSCA`/`FSRRA`/`FIPR` with documented error bounds; never approximate a function shared with gameplay.
- **Retail PowerVR2 hardware:** Never `memcpy` or emit byte stores (`mov.b`) into `DDSCAPS_VIDEOMEMORY` surfaces; use 16-bit/32-bit aligned stores (`DCV_CopyVRAM16`).
- **Stale P0 warning:** Ignore the 2026-12-01 17:57 `L_DARKSTAR_UPLINK_POKE646_CSTRIKE_DECAY_GE_FIX/build.log` (977 errors on `message.cpp`/`weapons.h`/`player.h`) — it predated merging PR #16 into `master`. Counter-Strike (`cstrike`), TFC, and Decay remain content-only (no compatible game source).
- **Zero proprietary uploads:** Never commit/upload `.gdi`, `.cdi`, `.bsp`, `.wad`, `.pak`, `.mdl`, `.spr`, `.wav`, BIOS dumps, or proprietary SDK/compiler binaries.
