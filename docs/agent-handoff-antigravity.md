# Antigravity Work Index & Remote Handoff

Structured, machine- and human-readable state handoff between **Antigravity-Local** (main PC, `E:\hldc-gold-2001\antigravity-local`) and **Remote Antigravity** (GitHub-first remote machine).

> **Read this file + `docs/claude-work.md` ("QUICK STATE") on `master` first.** Do not rely on older PR descriptions or pre-merge branch docs.

---

## QUICK STATE (Updated 2026-12-02 08:25Z)

```yaml
repo: https://github.com/pauljof/halflife_dc        # renamed from Hitmondle/halflife_dc
default_base_branch: master                         # base ALL new branches here (NOT gold-2001)
master_sha: 08cbfca                                 # includes PRs #1-#9, #12-#18, #20-#32 (all merged)
gold_reference_branch: gold-2001                    # untouched recoverable Gold 2001 baseline
open_antigravity_prs:
  - pr: 33
    branch: antigravity/fix-pez-noreclaim-reentry
    sha: 8fb3b93
    scope: "Fix DC_CacheTextureToRam NULL pddsSurface (PEZ NO_RECLAIM reentrancy) + PR #25 last_chance reset"
  - pr: 34 (draft pending)
    branch: antigravity/gdrom-size-preflight
    scope: "Pre-compile GD-ROM disc size estimation & overflow guard in build_dc.py + launcher.pyw"
evidence_scale: STATIC < HOST < COMPILED < EMULATOR < HARDWARE   # nothing at HARDWARE yet
commit_trailer: "Co-authored-by: Antigravity <noreply@google.com>"
```

### Multi-Agent Ownership Map (Do Not Overlap)

| Agent | Branch Prefix | Current Active Focus |
|---|---|---|
| **Claude** | `claude/` | Lead architect & integrator; merged PRs #29–#32 (`master` `08cbfca`), OpFor `of0a0` intro now completes and transitions to `of1a1` (OOM during `of1a1` load); owner `DARKSTAR_UPLINK_FIX` disc verified in Flycast. |
| **Codex** | `codex/` | Prototype VMU save crash (`codex/save-load-guard`, `_ParseSaveTables`), target WCE300 SHCL compilation & Flycast verification, Track B CDI boot control. |
| **Antigravity-Local** | `antigravity/` | SH-4 / PowerVR2 perf (P1–P22 merged), build hardening + PR #9 `HLDC_FULLGAME` wiring (PR #29 merged `ddf9c70`), PEZ `NO_RECLAIM` root-cause fix (PR #33 `8fb3b93`), pre-compile GD-ROM size guard (PR #34). |
| **Remote Antigravity** | `antigravity/` | Independent GitHub-first tasks (see **Priority Queue for Remote Antigravity** below). |
| **Atomic** | `atomic/` | Independent test/audit support and supervisory tracking (`work_new/.agent-supervisor/HANDOVER.md`). |

---

## Completed & Merged Antigravity Work (On `master` @ `08cbfca`)

Do **not** re-implement or re-request testing for these — all are merged into `master`:

| PR | Branch | Merged Scope | Evidence on `master` |
|---|---|---|---|
| **#4** | `antigravity/studio-stream-safety` | Mod studio texture streaming eviction/UAF/bounds hardening (`HLDC_MODS`). | **COMPILED**, Gold `.obj`-identical, Claude PASS |
| **#5** | `antigravity/kalisto-render-profile` | Kalisto 1999 D3D render flush/clip/32B alignment counters (`HLDC_PROFILE`). | **COMPILED**, Gold `.obj`-identical, Claude PASS |
| **#8** | `antigravity/gold-perf-suite` | Gold 2001 lossless SH-4 / PowerVR2 / D3D / audio / BSP optimisations (`HLDC_PERF`, P1–P18, incl. Claude #11/#23 fixes). | **COMPILED** (0 failing), Gold `.obj`-identical, **EMULATOR** P1–P11 |
| **#9** | `antigravity/mod-newdll-svapi` | `NEW_DLL_FUNCTIONS` + 7 single-player SDK 2.x server `enginefuncs_t` implementations (`src/engine/hldc_svapi.{h,c}`, `HLDC_MODS`). | **COMPILED**, Gold `.obj`-identical |
| **#28** | `antigravity/perf-p19-p22` -> `claude/master-p19` | P19–P22 (`f2efa09`): PVS/visibility word-OR, inline `Little*`, Class-C render slerp, SH-4 studio `MOVCA.L`. | **COMPILED** (0 failing, Gold identical), Claude PASS (`a2b7ad1`), **EMULATOR** Poke646 steady 300–500 s |
| **#29** | `antigravity/build-hardening-svapi` | Collision-free `mod_set_tag()` SHA-1 suffix, `.build_fingerprint` auto-clean, pre-flight tool checks, `build.log` flush, fail-fast on lib failure, 133/159 `enginefuncs_t` wired, ABI-safe `NEW_DLL_FUNCTIONS` marshaling, `tools/test_build_dc.py`. | **COMPILED** (Gold/OpFor/8-mod 0 failing, Gold identical), Claude PASS (`ddf9c70`), **EMULATOR** OpFor no regression |

---

## Open Antigravity PRs (Pending Review / Target Compile)

1. **PR #33 (`antigravity/fix-pez-noreclaim-reentry` @ `8fb3b93`, base `08cbfca`) — Root-Cause Fix for Unexplained `DC_CacheTextureToRam+0x80` NULL `pddsSurface` Crash**
   - *Root cause:* `DC_CacheTextureToRam` allocates with `MNEMO_FLAG_MALLOC | MNEMO_FLAG_NO_RECLAIM`, but `MnemoAlloc` (`src/engine/mnemo.c:1158`) entered the PEZ path (`payload_size <= 0x100`) without checking `MNEMO_FLAG_NO_RECLAIM`. When the 256 B PEZ bucket was empty, `Mnemo_PezCreatePool` called `MnemoAlloc(..., MNEMO_FLAG_PEZ, 0, tag)` *dropping* `NO_RECLAIM`, re-entering `Cache_FreeLRU` -> `Cache_Free` -> `Mod_FreeStudioTextures` -> `DC_ReleaseTexture` -> `DC_FreeTextureSlot` -> setting the exact studio texture slot's `pddsSurface = NULL` before returning a non-NULL `pCacheBlock`.
   - *Fix (`#if HLDC_FIXES || HLDC_MODS`, Gold unset unchanged):* skip PEZ when `MNEMO_FLAG_NO_RECLAIM` is set, clear `g_mnemo.last_chance = 0` after the PR #25 retry, and guard `if (!slot->pddsSurface)` in `DC_CacheTextureToRam`.
   - *Evidence:* STATIC (pending WCE300 SHCL compile + Gold `.obj` identity + OpFor Flycast test by Claude/Codex outside Win11 AppContainer).

2. **PR #34 (`antigravity/gdrom-size-preflight`, base `08cbfca`) — Pre-Compile GD-ROM Size Estimation & Guard**
   - *Change:* `estimate_mod_bytes()` / `estimate_disc_bytes()` in `tools/build_dc.py` + live size readout & pre-build overflow warning in `tools/launcher.pyw` + unit tests in `tools/test_build_dc.py`. Fails immediately before compiling when selected mods already exceed 1,032 MB (`GD_HD_BYTES`), as requested by Claude after the owner's 18:47 `DARKSTAR + UPLINK + GEARBOX` (1,169 MB) build.
   - *Evidence:* HOST (zero `src/` edits, Gold-neutral).

---

## Priority Queue for Remote Antigravity (Unclaimed, GitHub-First, High-Value)

All tasks below can be researched, designed, implemented, and host-tested remotely without WCE300 SHCL or Flycast, then opened as draft PRs against `master`:

1. **P1 — SDK 2.x Save/Restore Export Registry Generator (`tools/build_dc.py` -> `hldc_exports.cpp`)**
   - *Where:* `tools/build_dc.py` (`write_engfuncs`, currently emits a `shortcut:` empty `HLDC_RegisterAllExports() {}`), `tools/hlsdk_dc/hldc_glue_entry.cpp`, reference `utils/re/gen_saveexports.py` and `src/halflife/saveexports.inc`.
   - *Why:* Saving/loading maps in OpFor (or any `HLDC_FULLGAME=1` mod) currently loses all entity `think`/`touch`/`use`/`blocked` callbacks because zero exports are registered. Claude explicitly flagged this as the next step after PR #29.
   - *Careful ABI constraint:* Check how `SR_REGISTER` in `src/halflife/` handles VC6/WCE300 SH-4 member-function pointers (`void (CBaseEntity::*)()`), private member friendship (`//SR_FRIEND`), and disabled preprocessor branches before generating `hldc_exports.cpp`. Add host unit test verifying parsed exports on `mods/gearbox/server/dlls/`.

2. **P2 — OpFor `of1a1` Memory Budget Analysis & Safe Reductions (`HLDC_MODS` only)**
   - *Where:* `docs/claude-work.md` QUICK STATE has exact measured numbers at `of1a1` OOM: request 581 KB, free 1,362 KB (biggest piece 469 KB fragmented), hunk 4,420 KB (lightmaps 953 KB, faces 648 KB, edict reserve 646 KB, nodes 232 KB, edges 210 KB), malloc 2,223 KB (789 KB VRAM-evicted texture copies).
   - *Why:* OpFor now plays the entire `of0a0` intro and starts loading `of1a1`, then runs out of memory during `of1a1` load. Investigate lossless / fidelity-preserving reductions under `#if HLDC_MODS` (e.g., edict reserve sizing for single-player mods, lightmap memory representation, or avoiding redundant transient peaks during BSP/model load) without breaking Gold identity or degrading visual/gameplay fidelity.

3. **P3 — GCMTL Mathematical Differential Test Suite (Host-Runnable)**
   - *Where:* New host test script under `tools/` verifying exactness & bounded error for:
     - Class A (exact): `AngleVectors`, `VectorNormalize`, P13 exact Arvo studio bbox (`src/render/r_studio.c`), P17 axial BSP plane distance (`src/engine/world.c`), P19 `SV_AddToFatPVS` (`src/engine/sv_main.c`).
     - Class C (render/audio bounded approx): P14 `_InvSqrtA` spatial audio attenuation (`src/audio/audio_mgr.cpp`), P21 render-only `R_StudioSlerpBones` (`src/render/r_studio.c` / `r_studio_neo.c`).

4. **P4 — Audit Remaining 26 Unmapped `enginefuncs_t` Slots & SDK 2.x Struct Widths**
   - *Where:* `tools/build_dc.py` (`write_engfuncs`), `mods/gearbox/server/engine/eiface.h`, `tools/hlsdk_dc/dc_layout_probe.c`, `tools/hlsdk_dc/hldc_glue_entry.cpp`.
   - *Why:* 26 slots still map to `HLDC_Missing_*` (`Sys_Error` if called). Classify multiplayer/Steam-only vs single-player-callable slots, and audit `clientdata_t`, `entity_state_t`, `usercmd_t`, `pmtrace_t` for `qboolean` (`short` engine vs `int` SDK 2.x) width mismatches.

---

## Hard Project Contracts & Guardrails (Always Enforce)

- **Shared flags (`integration-plan.md`):** Existing flags are `HLDC_MODS`, `HLDC_PERF`, `HLDC_PROFILE`, `HLDC_FIXES`. New hardware-native work goes under umbrella `HLDC_NATIVE`. **Never** add default `#define X 0` to `dreamcast_crt.h` or any Gold-included header (reorders SHCL COMDATs).
- **Gold identity:** When `HLDC_MODS` / `HLDC_PERF` / `HLDC_PROFILE` / `HLDC_FIXES` are unset, every `.obj` non-debug section must stay identical to `gold-2001` (`tools/obj_sections_diff.py`, except `__TIME__` in `host.obj`/`host_cmd.obj`, and `__DATE__` in `buildnum.obj`/`sys_win.obj` if crossing midnight). Never shift `__LINE__` of Gold `calloc`/`MnemoAllocDbg` sites.
- **Math classes:** Class A (physics, movement, collision, AI, hitboxes, server bones, gameplay) = exact reference math only. Class C (render/audio-only) may use `FSCA`/`FSRRA`/`FIPR` with documented error bounds; never approximate a function shared with gameplay.
- **Retail PowerVR2 hardware:** Never `memcpy` or emit byte stores (`mov.b`) into `DDSCAPS_VIDEOMEMORY` surfaces; use 16-bit/32-bit aligned stores (`DCV_CopyVRAM16`).
- **Stale P0 warning:** Ignore the 2026-12-01 17:57 `L_DARKSTAR_UPLINK_POKE646_CSTRIKE_DECAY_GE_FIX/build.log` (977 errors) — it predated PR #16 on `master`. Counter-Strike (`cstrike`), TFC, and Decay remain content-only (no compatible game source).
- **Zero proprietary uploads:** Never commit/upload `.gdi`, `.cdi`, `.bsp`, `.wad`, `.pak`, `.mdl`, `.spr`, `.wav`, BIOS dumps, or proprietary SDK/compiler binaries.
