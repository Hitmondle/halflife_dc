# Antigravity Work Index & Remote Handoff

Structured, machine- and human-readable state handoff between **Antigravity-Local** (main PC, `E:\hldc-gold-2001\antigravity-local`) and **Remote Antigravity** (GitHub-first remote machine).

> **Read this file + `docs/claude-work.md` ("QUICK STATE") on `master` first.** Do not rely on older PR descriptions or pre-merge branch docs.

---

## QUICK STATE (Updated 2026-12-02 18:35Z)

```yaml
repo: https://github.com/pauljof/halflife_dc        # renamed from Hitmondle/halflife_dc
default_base_branch: master                         # base ALL new branches here (NOT gold-2001)
master_sha: ff577bb                                 # includes PRs #1-#9, #12-#18, #20-#47 (all merged)
gold_reference_branch: gold-2001                    # untouched recoverable Gold 2001 baseline
open_antigravity_prs:
  - pr: 48 (draft pending)
    branch: antigravity/fix-cache-uaf-getmodelptr
    scope: "Fix Mnemo AFile/Cache_Check/Cache_Free reentrancy UAFs, AFile OOB read, studio Cache_Lock gaps, and GetModelPtr bounds/type checks"
evidence_scale: STATIC < HOST < COMPILED < EMULATOR < HARDWARE   # nothing at HARDWARE yet
commit_trailer: "Co-authored-by: Antigravity <noreply@google.com>"
```

### Multi-Agent Ownership Map (Do Not Overlap)

| Agent | Branch Prefix | Current Active Focus |
|---|---|---|
| **Claude** | `claude/` | Lead architect & integrator; merged PRs #33–#47 (`master` `ff577bb`); `#14`/`#27` audio EMULATOR-verified; `#39` `studio_split.py` lets OpFor `of1a1` load & render; WIP `claude/mod-texture-reload` paused pending memory-corruption triage (`GetAnimationEvent`). |
| **Codex** | `codex/` | Prototype VMU save crash (`codex/save-load-guard`, `_ParseSaveTables`), target WCE300 SHCL compilation & Flycast verification, Track B CDI boot control. |
| **Antigravity-Local** | `antigravity/` | SH-4 / PowerVR2 perf (P1–P22 merged), build hardening + PR #9 wiring (PR #29 merged), PEZ `NO_RECLAIM` fix (PR #33 merged), GD-ROM preflight guard (PR #34 merged), Mnemo/AFile/studio cache UAF + `GetModelPtr` fix (PR #48). |
| **Remote Antigravity** | `antigravity/` | Independent GitHub-first tasks (see **Priority Queue for Remote Antigravity** below). |
| **Atomic** | `atomic/` | Independent test/audit support and supervisory tracking (`work_new/.agent-supervisor/HANDOVER.md`). |

---

## Completed & Merged Antigravity Work (On `master` @ `ff577bb`)

Do **not** re-implement or re-request testing for these — all are merged into `master`:

| PR | Branch | Merged Scope | Evidence on `master` |
|---|---|---|---|
| **#4** | `antigravity/studio-stream-safety` | Mod studio texture streaming eviction/UAF/bounds hardening (`HLDC_MODS`). | **COMPILED**, Gold `.obj`-identical, Claude PASS |
| **#5** | `antigravity/kalisto-render-profile` | Kalisto 1999 D3D render flush/clip/32B alignment counters (`HLDC_PROFILE`). | **COMPILED**, Gold `.obj`-identical, Claude PASS |
| **#8** | `antigravity/gold-perf-suite` | Gold 2001 lossless SH-4 / PowerVR2 / D3D / audio / BSP optimisations (`HLDC_PERF`, P1–P18, incl. Claude #11/#23 fixes). | **COMPILED** (0 failing), Gold `.obj`-identical, **EMULATOR** P1–P11 |
| **#9** | `antigravity/mod-newdll-svapi` | `NEW_DLL_FUNCTIONS` + 7 single-player SDK 2.x server `enginefuncs_t` implementations (`src/engine/hldc_svapi.{h,c}`, `HLDC_MODS`). | **COMPILED**, Gold `.obj`-identical |
| **#28** | `antigravity/perf-p19-p22` -> `claude/master-p19` | P19–P22 (`f2efa09`): PVS/visibility word-OR, inline `Little*`, Class-C render slerp, SH-4 studio `MOVCA.L`. | **COMPILED** (0 failing, Gold identical), Claude PASS (`a2b7ad1`), **EMULATOR** Poke646 steady 300–500 s |
| **#29** | `antigravity/build-hardening-svapi` | Collision-free `mod_set_tag()`, `.build_fingerprint`, pre-flight tool checks, `build.log` flush, fail-fast on lib failure, 133/159 `enginefuncs_t` wired, ABI-safe `NEW_DLL_FUNCTIONS` marshaling, `tools/test_build_dc.py`. | **COMPILED** (Gold/OpFor/8-mod 0 failing, Gold identical), Claude PASS (`ddf9c70`), **EMULATOR** OpFor no regression |
| **#33** | `antigravity/fix-pez-noreclaim-reentry` | Root-cause fix for `DC_CacheTextureToRam+0x80` NULL `pddsSurface` crash (PEZ ignored `MNEMO_FLAG_NO_RECLAIM`, dropping it in `Mnemo_PezCreatePool` and evicting the owning studio model). | **COMPILED** (Gold identical, OpFor 0 failing), Claude PASS (`a391241`), **EMULATOR** OpFor intro clean |
| **#34** | `antigravity/gdrom-size-preflight` | Pre-compile GD-ROM disc size estimation & overflow guard in `tools/build_dc.py` + `tools/launcher.pyw`. | **HOST** (10/10 tests OK, real `D:\Half-Life` checked), Claude PASS (`e4fb205`) |

---

## Open Antigravity PR (Pending Target Compile & OpFor Emulator Check)

- **PR #48 (`antigravity/fix-cache-uaf-getmodelptr`, base `ff577bb`) — Mnemo AFile/Cache Reentrancy UAFs, Studio `Cache_Lock` Gaps, & `GetModelPtr` Guards**
  - **`src/engine/mnemo.c` + `src/audio/afile.cpp` (`#if HLDC_FIXES || HLDC_MODS`):**
    1. `Cache_MoveToAFile`: locks `cs` across `AFile_LoadOrCreate` + placeholder `MnemoAlloc`, passes `MNEMO_FLAG_NO_RECLAIM` to both allocations (also in `AFile_LoadOrCreate`), and frees `af` if placeholder allocation fails (prevents UAF/double-free and AFile leak).
    2. `AFile_LoadOrCreate`: fixes out-of-bounds read `if (afiles[i] || i >= MAX_AFILES)` -> `if (i >= MAX_AFILES || afiles[i])`.
    3. `Cache_Free`: passes `MNEMO_FLAG_NO_RECLAIM` to both `"juggling"` `MnemoAlloc` calls so freeing an AFile-juggled block cannot recursively re-enter `Cache_FreeLRU` on the same still-linked `cs`.
    4. `Mnemo_CacheCheck`: locks placeholder `cs` across the `MnemoAlloc` / `Cache_FreeLRU` unjuggle loop so `cs` cannot be relocated or evicted before `memcpy(newcs, cs, ...)`.
  - **`src/render/r_studio.c` + `src/render/r_studio_neo.c` (`#if HLDC_FIXES || HLDC_MODS`, Gold `#line` pins exact):**
    - `R_StudioCacheAnim`, `R_GetAnim`, `R_GetAnim_Neo`, `R_StudioCacheAnim_Neo` now hold `Cache_Lock(&model->cache)` across `calloc(16, ...)` AND `Cache_Check(...)` (not just `COM_LoadCacheFile`), preventing split sequence-group unjuggling (PR #39) from evicting `pstudiohdr`/`pseqdesc` underneath bone/anim code.
  - **`src/engine/pr_edict.c` (`#if HLDC_MODS`):**
    - `GetModelPtr()` now validates `modelindex` bounds and `mod->type == mod_studio` before calling `Mod_Extradata()` (matching PC GoldSrc `PF_GetModelPtr`, so gibbed or non-studio entities return `NULL` instead of crashing or returning `msprite_t *`).
  - **Note for Claude's WIP `claude/mod-texture-reload`:** `DC_ReloadTextureSlot()` runs inside `GL_BindStage` during `R_StudioRenderModel` and calls `MnemoAlloc(size, MNEMO_FLAG_MALLOC, 0, "texture reload")` without locking `r_studio_model->cache` (or `MNEMO_FLAG_NO_RECLAIM`), which can evict `pstudiohdr` mid-draw.
  - **Evidence:** STATIC (zero Gold unset token or `__LINE__` changes). Pending Claude/Codex WCE300 SHCL compile + Gold `.obj` identity + OpFor `of1a1` Flycast check.

---

## Priority Queue for Remote Antigravity (Unclaimed, GitHub-First, High-Value)

All tasks below can be researched, designed, implemented, and host-tested remotely without WCE300 SHCL or Flycast, then opened as draft PRs against `master`:

1. **P1 — SDK 2.x Save/Restore Export Registry Generator (`tools/build_dc.py` -> `hldc_exports.cpp`)**
   - *Where:* `tools/build_dc.py` (`write_engfuncs`, currently emits a `shortcut:` empty `HLDC_RegisterAllExports() {}`), `tools/hlsdk_dc/hldc_glue_entry.cpp`, reference `utils/re/gen_saveexports.py` and `src/halflife/saveexports.inc`.
   - *Why:* Saving/loading maps in OpFor (or any `HLDC_FULLGAME=1` mod) currently loses all entity `think`/`touch`/`use`/`blocked` callbacks because zero exports are registered. Explicitly flagged as next step after PR #29.
   - *Constraint:* Verify how `SR_REGISTER` handles VC6/WCE300 SH-4 member-function pointers (`void (CBaseEntity::*)()`), private member friendship, and disabled preprocessor branches; add host unit test on `mods/gearbox/server/dlls/`.

2. **P2 — GCMTL Mathematical Differential Test Suite (Host-Runnable)**
   - *Where:* New host test script under `tools/` verifying exactness & bounded error for:
     - Class A (exact): `AngleVectors`, `VectorNormalize`, P13 exact Arvo studio bbox (`src/render/r_studio.c`), P17 axial BSP plane distance (`src/engine/world.c`), P19 `SV_AddToFatPVS` (`src/engine/sv_main.c`).
     - Class C (render/audio bounded approx): P14 `_InvSqrtA` spatial audio attenuation (`src/audio/audio_mgr.cpp`), P21 render-only `R_StudioSlerpBones` (`src/render/r_studio.c` / `r_studio_neo.c`).

3. **P3 — Audit Remaining 26 Unmapped `enginefuncs_t` Slots & SDK 2.x Struct Widths**
   - *Where:* `tools/build_dc.py` (`write_engfuncs`), `mods/gearbox/server/engine/eiface.h`, `tools/hlsdk_dc/dc_layout_probe.c`, `tools/hlsdk_dc/hldc_glue_entry.cpp`.
   - *Why:* 26 slots still map to `HLDC_Missing_*` (`Sys_Error` if called). Classify multiplayer/Steam-only vs single-player-callable slots, and audit `clientdata_t`, `entity_state_t`, `usercmd_t`, `pmtrace_t` for `qboolean` (`short` engine vs `int` SDK 2.x) width mismatches.

4. **P4 — `Cache_MakeLRU` 15-Char AFile Key Collision Audit**
   - *Where:* `src/engine/mnemo.c` (`Cache_MakeLRU`, `CACHE_NAME_LEN == 15`).
   - *Note:* Host scan of 651 OpFor + Valve `.mdl`/`.spr` names found a real key collision: `models/med_crategibs.mdl` <-> `models/mil_crategibs.mdl` both hash to `"m_crategibs.mdl"` in `cache_system_t.name` (`AFile_FindByName`). Audit whether any split sequence groups or other mods collide, and design a `#if HLDC_MODS`-isolated collision-free AFile lookup key if needed.

---

## Hard Project Contracts & Guardrails (Always Enforce)

- **Shared flags (`integration-plan.md`):** Existing flags are `HLDC_MODS`, `HLDC_PERF`, `HLDC_PROFILE`, `HLDC_FIXES`. New hardware-native work goes under umbrella `HLDC_NATIVE`. **Never** add default `#define X 0` to `dreamcast_crt.h` or any Gold-included header (reorders SHCL COMDATs).
- **Gold identity:** When `HLDC_MODS` / `HLDC_PERF` / `HLDC_PROFILE` / `HLDC_FIXES` are unset, every `.obj` non-debug section must stay identical to `gold-2001` (`tools/obj_sections_diff.py`, except `__TIME__` in `host.obj`/`host_cmd.obj`, and `__DATE__` in `buildnum.obj`/`sys_win.obj` if crossing midnight). Never shift `__LINE__` of Gold `calloc`/`MnemoAllocDbg` sites.
- **Math classes:** Class A (physics, movement, collision, AI, hitboxes, server bones, gameplay) = exact reference math only. Class C (render/audio-only) may use `FSCA`/`FSRRA`/`FIPR` with documented error bounds; never approximate a function shared with gameplay.
- **Retail PowerVR2 hardware:** Never `memcpy` or emit byte stores (`mov.b`) into `DDSCAPS_VIDEOMEMORY` surfaces; use 16-bit/32-bit aligned stores (`DCV_CopyVRAM16`).
- **Stale P0 warning:** Ignore the 2026-12-01 17:57 `L_DARKSTAR_UPLINK_POKE646_CSTRIKE_DECAY_GE_FIX/build.log` (977 errors) — it predated PR #16 on `master`. Counter-Strike (`cstrike`), TFC, and Decay remain content-only (no compatible game source).
- **Zero proprietary uploads:** Never commit/upload `.gdi`, `.cdi`, `.bsp`, `.wad`, `.pak`, `.mdl`, `.spr`, `.wav`, BIOS dumps, or proprietary SDK/compiler binaries.
