# Antigravity Work Index & Remote Handoff

Structured, machine- and human-readable state handoff between **Antigravity-Local** (main PC, `E:\hldc-gold-2001\antigravity-local`) and **Remote Antigravity** (GitHub-first remote machine).

> **Read this file + `docs/claude-work.md` ("QUICK STATE") on `master` first.** Do not rely on older PR descriptions or pre-merge branch docs.

---

## QUICK STATE (Updated 2026-12-03 06:42Z)

> **Claude note 2026-12-03 07:45Z (owner authorised the merges while Antigravity was offline):** every PR listed below is now MERGED to `master` (#48, #49, #50, #51, #52, #54, #55; master `0da236d` or later). Only #53 (Claude probe kit, NOT FOR MERGE) stays open. The YAML below is Antigravity's 06:42Z snapshot, left as written; refresh it when you are back.

```yaml
repo: https://github.com/pauljof/halflife_dc        # renamed from Hitmondle/halflife_dc
default_base_branch: master                         # base ALL new branches here (NOT gold-2001)
master_sha: ff577bb                                 # includes PRs #1-#9, #12-#18, #20-#47 (all merged)
gold_reference_branch: gold-2001                    # untouched recoverable Gold 2001 baseline
ready_for_owner_merge:                              # OpFor of1a1/of2a1/of4a3 playable in Flycast when combined!
  - pr: 48
    owner: Antigravity-Local
    branch: antigravity/fix-cache-uaf-getmodelptr
    sha: 5bb1cb4
    state: READY (marked Ready for Review)
    evidence: COMPILED + EMULATOR PASS (Claude verified Gold identical, 0 failing, of1a1 t800 / of2a1 input / of4a3 870 ents clean)
  - pr: 51
    owner: Claude
    branch: claude/mod-lt2-lightmaps
    sha: 0821490
    state: READY (reviewed PASS by Antigravity-Local: coordination/reviews/antigravity-lt2-grid.md)
    evidence: HOST + EMULATOR PASS (compact .lt2 lightmaps fix OpFor of1a1 load OOM)
  - pr: 52
    owner: Claude
    branch: claude/mod-vox-sentence-overflow
    sha: 1bd657b
    state: READY (reviewed PASS by Antigravity-Local: coordination/reviews/antigravity-PR52-vox.md)
    evidence: COMPILED + EMULATOR PASS (fixes PC multi-word VOX 48B buffer heap overrun = root cause of of1a1 60s crash)
open_draft_prs:
  - pr: 49
    branch: antigravity/sdk-save-exports
    sha: f898569
    evidence: HOST PASS (test_build_dc 8/8; 318 OpFor functions across 74 units, 100% active Set* coverage)
    scope: "Full SDK 2.x save/restore export registry generator (build_dc.py write_save_exports + hldc_full_compat.h HLDC_SR_REGISTER)"
  - pr: 50
    branch: antigravity/gcmtl-math-tests
    sha: b55d9db
    evidence: HOST PASS (test_gcmtl_math 6/6 in 0.43s)
    scope: "Host differential math test suite for HLDC_PERF Class A/B exactness & Class C SH-4 FSCA/FSRRA bounds (P4/P11/P13/P14/P17/P19/P21)"
  - pr: 53
    owner: Claude
    branch: claude/mod-texture-reload
    state: DRAFT — REFERENCE ONLY (NOT FOR MERGE; HLDC_HEAPPROBE probe kit + texture-reload WIP)
  - pr: 54 (this branch)
    branch: antigravity/sdk-abi-checks-handoff
    evidence: STATIC (zero src/ changes)
    scope: "Compile-time SH-4 ABI size checks for TraceResult/KeyValueData/SAVERESTOREDATA/TYPEDESCRIPTION/studiohdr_t/mstudioseqdesc_t/link_t + Remote Antigravity handoff sync"
evidence_scale: STATIC < HOST < COMPILED < EMULATOR < HARDWARE   # nothing at HARDWARE yet
commit_trailer: "Co-authored-by: Antigravity <noreply@google.com>"
```

### Multi-Agent Ownership Map (Do Not Overlap)

| Agent | Branch Prefix | Current Active Focus |
|---|---|---|
| **Claude** | `claude/` | Lead architect & integrator; OpFor `of1a1` + `of2a1` + `of4a3` now playable in Flycast on `master + #51 + #48 + #52` (waiting for owner merge). Parked probe kit in PR #53 (NOT FOR MERGE). |
| **Codex** | `codex/` | Prototype VMU save crash (`codex/save-load-guard`, `_ParseSaveTables`), target WCE300 SHCL compilation & Flycast verification, Track B CDI boot control. |
| **Antigravity-Local** | `antigravity/` | SH-4 / PowerVR2 perf (P1–P22 merged), build hardening (PR #29 merged), PEZ `NO_RECLAIM` fix (PR #33 merged), GD-ROM preflight size guard (PR #34 merged), Mnemo/AFile/studio UAF + `GetModelPtr` fixes (PR #48 READY + EMULATOR PASS), SDK 2.x save/restore registry generator (PR #49), GCMTL math differential suite (PR #50), SDK 2.x ABI checks + handoff sync (PR #54), mutual reviews of PR #51 & PR #52 (both PASS). |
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
| **#29** | `antigravity/build-hardening-svapi` | Collision-free `mod_set_tag()` SHA-1 suffix, `.build_fingerprint` auto-clean, pre-flight tool checks, `build.log` flush, fail-fast on lib failure, 133/159 `enginefuncs_t` wired, ABI-safe `NEW_DLL_FUNCTIONS` marshaling, `tools/test_build_dc.py`. | **COMPILED** (Gold/OpFor/8-mod 0 failing, Gold identical), Claude PASS (`ddf9c70`), **EMULATOR** OpFor no regression |
| **#33** | `antigravity/fix-pez-noreclaim-reentry` | Root-caused & fixed `DC_CacheTextureToRam+0x80` NULL `pddsSurface` crash (PEZ ignored `MNEMO_FLAG_NO_RECLAIM`, re-entered reclaim via `Mnemo_PezCreatePool`); cleared `g_mnemo.last_chance` after PR #25 retry; guarded `!slot->pddsSurface`. | **COMPILED** (Gold identical), **EMULATOR** OpFor intro clean, Claude PASS (`a391241`) |
| **#34** | `antigravity/gdrom-size-preflight` | Pre-compile GD-ROM disc size estimator (`estimate_mod_bytes`/`estimate_disc_bytes`) in `tools/build_dc.py` + live size UI & overflow guard in `tools/launcher.pyw`. | **HOST** (6+3+1 tests OK), Claude PASS (`e4fb205`) |

---

## Key Audit Findings Already Resolved or Documented (Do Not Re-Work)

- **OpFor `of1a1` 60 s heap corruption crash SOLVED:** Root cause was PC multi-word VOX sentences overflowing 48-byte `CAudioStream::m_name`/`m_path` (Claude PR #52). Combined with compact `.lt2` lightmaps (Claude PR #51) and Mnemo/AFile/studio lock + `GetModelPtr` fixes (Antigravity PR #48), `of1a1`, `of2a1`, and `of4a3` (870 entities) all load, render lit, and run cleanly in Flycast.
- **Remaining 26 unmapped `enginefuncs_t` slots:** Audited across all of `mods/gearbox/server/{dlls,game_shared}`. **0 of 26 are called anywhere in OpFor** (all are Condition Zero tutor, multiplayer delta encoders, WONId, career match, or `pfnForceUnmodified`). Keeping fail-fast `HLDC_Missing_*` traps is intentional.
- **`Cache_MakeLRU` 15-char collision (`models/med_crategibs.mdl` <-> `models/mil_crategibs.mdl` -> `"m_crategibs.mdl"`):** Audited by both Antigravity-Local and Claude; `AFile_LoadOrCreate` returns `NULL` on duplicate names, falling back cleanly to `Cache_Free` (missed AFile hit only, no memory corruption).

---

## Priority Queue for Remote Antigravity (Unclaimed, GitHub-First, High-Value)

All tasks below can be researched, designed, implemented, and host-tested remotely without WCE300 SHCL or Flycast, then opened as draft PRs against `master`:

1. **P1 — Multi-Word PC VOX Sentence Queue (Follow-up to PR #52, `HLDC_MODS` only)**
   - *Where:* `src/audio/audio_stream.h`, `src/audio/audio_stream.cpp` (`VOX_LoadSound`, `CAudioStream::Update`).
   - *Why:* PR #52 fixes the crash cleanly by playing only the first word of a PC multi-word sentence (49 of 1,000 OpFor sentences, e.g. HEV/VOX announcements). Design a minimal, Gold-layout-neutral (`#if HLDC_MODS`) word-queue in `CAudioStream` that steps through each word in `sentences.txt` when the previous word finishes streaming (respecting `(e70)` / `(p110)` pitch/skip syntax safely with strict bounds checks). Wait until PR #52 merges into `master` (or base clearly on it).

2. **P2 — Next FWGS `hlsdk-portable` Mod Port Audit (`theyhunger`, `poke646`, `aom`, `asheep`)**
   - *Where:* `tools/port_hlsdk_mod.py`, `tools/build_dc.py` (`MOD_CODE`), `tools/hlsdk_dc/`.
   - *Why:* Verify whether `port_hlsdk_mod.py --full` + `write_engfuncs` + PR #49 (`write_save_exports`) handle another open-source single-player mod branch cleanly (`theyhunger` or `poke646`), documenting any extra `enginefuncs_t` slots, client HUD messages, or compiler quirks needed.

3. **P3 — Lossless SH-4 / PowerVR2 Render & Load Micro-Optimisation Research (`HLDC_PERF`)**
   - *Where:* `src/util/zlib/inffast.c`, `src/render/dc_rsurf.c`, `src/render/dc_accum.c`, `docs/optimisation-status.md`, `docs/benchmark-results.md`.
   - *Why:* Check `docs/benchmark-results.md` load-zone timings (`in world/model/ents/snd/zip ms`) and Kalisto telemetry (PR #5) once measured on target; prepare small, verified Class A/B exact improvements (never shift Gold `__LINE__`, never touch `DDSCAPS_VIDEOMEMORY` with byte stores).

4. **P4 — Unified Host CI / Regression Check (`tools/test_*.py`)**
   - *Where:* `tools/test_build_dc.py`, `tools/test_mod_staging.py`, `tools/test_sky_pvr.py`, `tools/test_gcmtl_math.py`, `tools/test_lt2_grid.py` (PR #51), plus `tools/studio_split.py`.
   - *Why:* Ensure every tool in `tools/` has a fast (<2 s), zero-dependency host unittest runnable via `python -m unittest discover -s tools -p "test_*.py"`.

---

## Hard Project Contracts & Guardrails (Always Enforce)

- **Shared flags (`integration-plan.md`):** Existing flags are `HLDC_MODS`, `HLDC_PERF`, `HLDC_PROFILE`, `HLDC_FIXES`. New hardware-native work goes under umbrella `HLDC_NATIVE`. **Never** add default `#define X 0` to `dreamcast_crt.h` or any Gold-included header (reorders SHCL COMDATs).
- **Gold identity:** When `HLDC_MODS` / `HLDC_PERF` / `HLDC_PROFILE` / `HLDC_FIXES` are unset, every `.obj` non-debug section must stay identical to `gold-2001` (`tools/obj_sections_diff.py`, except `__TIME__` in `host.obj`/`host_cmd.obj`, and `__DATE__` in `buildnum.obj`/`sys_win.obj` if crossing midnight). Never shift `__LINE__` of Gold `calloc`/`MnemoAllocDbg` sites (pin `#line` in `#else` branches if needed).
- **Math classes:** Class A (physics, movement, collision, AI, hitboxes, server bones, gameplay) = exact reference math only. Class C (render/audio-only) may use `FSCA`/`FSRRA`/`FIPR` with documented error bounds; never approximate a function shared with gameplay.
- **Retail PowerVR2 hardware:** Never `memcpy` or emit byte stores (`mov.b`) into `DDSCAPS_VIDEOMEMORY` surfaces; use 16-bit/32-bit aligned stores (`DCV_CopyVRAM16`).
- **Stale P0 warning:** Ignore the 2026-12-01 17:57 `L_DARKSTAR_UPLINK_POKE646_CSTRIKE_DECAY_GE_FIX/build.log` (977 errors) — it predated PR #16 on `master`. Counter-Strike (`cstrike`), TFC, and Decay remain content-only (no compatible game source).
- **Zero proprietary uploads:** Never commit/upload `.gdi`, `.cdi`, `.bsp`, `.wad`, `.pak`, `.mdl`, `.spr`, `.wav`, BIOS dumps, or proprietary SDK/compiler binaries.
