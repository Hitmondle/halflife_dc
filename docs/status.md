# Status / continuation record

## Claim — Codex — 2026-11-30 23:58 UTC
Branch: codex/kalisto-audit
Area: Track Gold — rendering performance review
Goal: Complete the static audit of the March 1999 Kalisto Dreamcast Direct3D recommendations against `src/render`.
Status: released — static source audit recorded; no rendering behavior changed. Runtime measurements remain a separate follow-up.

_Last updated: 2026-11-29_

## Repository
- Local clone: `E:\hldc-gold-2001\halflife_dc`, branch `gold-2001`.
- Upstream: https://github.com/maximqaxd/halflife_dc, default branch `master`,
  baseline commit `a6cc5b7f44ab90624186d087d02161e12e381be7` (2026-09-16, "network: support serial PPP
  in universal image"), 250 commits. Tag `baseline-upstream-a6cc5b7`.
- Fork: https://github.com/Hitmondle/halflife_dc (public, owner approved), remote `origin`.
  Pushed: `gold-2001`, `mod-framework`, tag `baseline-upstream-a6cc5b7`.
- Branches: `gold-2001` (tracks origin), `mod-framework`, `master` tracks upstream.
- Commit identity (repo-local): `Hitmondle <Hitmondle@users.noreply.github.com>`.
- Licensing: upstream has **no LICENSE file** (all rights reserved by default). It contains Valve SDK-derived
  code, reverse-engineered engine code, and ships Microsoft WinCE SDK 2.1 / DX6 headers+libs and
  `deploy/0winceos.bin`. A GitHub fork is allowed by GitHub ToS; publishing our changes publicly is a
  decision for the owner (see Blockers).

## Environment found
| Item | State |
|---|---|
| git 2.55 | ok |
| GitHub CLI `gh` / git credentials | **missing** — cannot fork or push yet |
| Visual C++ 6.0 | `D:\Visual Studio 6\VC98` (x86 `CL.EXE` only) |
| Windows CE Toolkit for Dreamcast compiler (`shcl.exe`, `shasm.exe`, WCE link) | **missing** — cannot build |
| WinCE SDK 2.1 headers/libs, DX6 headers/libs | in repo (`wcesdk211/`, `dx6sdk/`) |
| `buildgdi.exe`, `ip.bin` | in repo `utils/` (gitignored upstream but present in clone) |
| Flycast | `D:\Flycast\flycast.exe`, Sh4Clock=200, dynarec on |
| Python | 3.14.6 |
| Prototype GDI | `D:\ROMS\DC\Half-Life\Half-Life.GDI` (5 tracks) |
| Free space | C: ~5.8 GB, D: ~6.2 GB, E: ~57 GB → all output on E: |

## Prototype verification
- 738 files, 488,940,705 bytes in the high-density ISO (manifest: `E:\hldc-gold-2001\work\prototype_manifest.tsv`).
- `HALFLIFE_DC.EXE` on the disc is byte-identical to `RE/HALFLIFE_DC.EXE` in the repo
  (SHA-1 `1efeb2564752d9d295ac0e423c7d604baa3a5d68`). This is the binary the reconstruction diffs against.
- Track layout: t1 data LBA 0, t2 audio 756, t3 data 45000, t4 audio 309713, t5 data 310314.
  Files sit in both t3 and t5 (e.g. `US_WARN.DA` at 308981, WADs from 310314).

## Toolchain and first build (2026-11-29)
- Compiler: Windows CE Toolkit for VC6, `E:\VCplusplus6\WCE\WCE211\BIN` (owner-installed by copy).
  SHCL 12.00.8281 for Hitachi SH, LINK 6.01.8285. VC6 copy at `D:\Visual Studio 6` (not registry-installed;
  VC6 SETUP.EXE is blocked on Windows 11, not needed).
- Original EXE header: linker 6.01, subsystem 2.12, timestamp 2001-05-11 02:48:53 UTC.
- `tools/build_dc.py` builds all four projects from the .dsp files (no IDE). Release macros:
  CEVersion=211, CEConfigName=DRAGON, CESubsystem=windowsce,2.12.
- **Compiler problem:** back-end 8281 crashes (CBE6051, 0xe0000043) on `cl_input.c` (CAM_Init),
  `sv_phys.c` (~SV_Trace_Toss) and `zap.cpp` at every optimisation level. Upstream builds with eMbedded
  Visual C++ (newer SH compiler). `--ice-fallback` recompiles only those files (/Od, or without /Qfast for
  zap.cpp) and prints a non-faithful warning. Need a newer SH-4 compiler (eVC 3.0 or a Dragon SDK compiler
  update) for a faithful baseline.
- Result (fallback build) vs original: .text 0x16B8C0 vs 0x1677D0 (+1.1%), .rdata 0x1F7D1 vs 0x1915D,
  .data virtual 0x1BBC55 vs 0x1ACAD9 (+60 KiB, check RAM budget later), .pdata 0xB030 vs 0xB318.
- Disc: `utils\buildgdi.exe -rebuild` with only HALFLIFE_DC.EXE overlaid → `work\gdi_baseline_ice\`.
  Manifest diff: 737/738 files byte-identical, only the EXE differs, **but every file's LBA moved**, so
  load-time comparisons must use discs mastered the same way (or a mastering tool that keeps layout).
  `deploy/0winceos.bin` == prototype 0WINCEOS.BIN (sha1 ae80e36d…).
- **Emulator tested:** `tools/flycast_boot_test.ps1` → boots to the title screen ("Press Start") in Flycast.
  Gameplay not yet tested.

## Compiler resolved (2026-11-29)
- eMbedded Visual Tools 3.0 at `E:\Microsoft eMbedded Tools\EVC\` (owner-installed). Tested SH-4 compilers:
  WCE211 12.00.8281 and WCE212 12.00.8370 (linker 6.01.8463) both ICE on the same 3 files.
  **WCE300 SHCL 12.01.0014 / LINK 6.20.8700 builds all 234 files at full /O2 with no errors.** Now the default.
  eVT 3.0 shipped in 2000, so it is a plausible June 2001 toolchain. eVC 4.0 (Downloads) not needed.
- WCE300 build vs original: .text 0x16A3CC vs 0x1677D0 (+0.5%), .rdata 0x1AC3E vs 0x1915D, .data virtual
  0x1BB9D5 vs 0x1ACAD9 (+60 KiB), new `.edata` 0x4B91 (exports; original has none, investigate:
  likely `__declspec(dllexport)` in sources, costs RAM). Same 7 imported DLLs. Subsystem 2.12.
- **Emulator tested:** `work\gdi_baseline_wce300\` boots to title screen in Flycast. This is the working
  baseline build (`obj\WCE300Rel`). Gameplay not yet tested.

## Smoke test and profiling (2026-11-29)
- Linking with LINK 6.01 (WCE212) removes the 19 KB `.edata` linker 6.20 emitted for 543 `dllexport`
  think functions. Save/restore uses its own registry (`cbase.cpp`, 285 of 512 slots), not PE exports.
  Release EXE now has the original's 4 sections.
- **Emulator tested:** title → menu → New Game → Hazard Course and Half-Life (Easy) load; input works;
  tram ride runs through c0a0…c0a0e transitions. Not yet tested: save/load, Blue Shift, later chapters.
- `HLDC_PROFILE` overlay (frame stats, load time, disc I/O per load and per spike). Release `.text` is
  byte-identical with it off (profiler is compiled inside dc_d3d.c only when enabled).
- First numbers in `docs/benchmark-results.md`. Load time is mostly CPU, not disc; spikes are not I/O.
- Leads noted: `Sys_FloatTime` uses 1 ms `GetTickCount` (QPC is initialised but unused) → pacing jitter
  candidate. `DC_fread` does one ReadFile per record (bad if any caller uses size 1).

## Done
- Baseline tag, branches, remote renamed to `upstream`.
- `tools/gdi_manifest.py`: read-only GDI ISO walker (manifest + extract).
- CLAUDE.md, this file, condensed spec.

## Blockers (need the owner)
1. **SH-4 toolchain.** Install the *Windows CE Toolkit for Visual C++ 6.0* Dreamcast edition (Dragon SDK
   toolkit: `shcl.exe`, `shasm.exe`, WCE linker, VC6 platform add-in). Without it nothing can be compiled,
   so no baseline build, no benchmarks, no optimisation can be verified.
   VS6WCE.ISO downloaded, MD5 e28860bac628aac36e1cf01f97e05415 matches archive.org. Extracted (no execution)
   to `E:\hldc-gold-2001\downloads\vs6wce_iso\`. Contains the generic Windows CE Toolkit for VC6:
   `VC60_WINCETK\VCCE\SETUP.EXE` and loose compilers at `VCCE\WCE\WCE211\BIN\` (SHCL.EXE, SHASM.EXE,
   C1_SH/C1XX_SH/CBE, LINK.EXE). **No file is Authenticode-signed**, so Claude does not run them; the owner
   runs the installer into `D:\Visual Studio 6`. HPC/PsPC SDKs, VB toolkit and DirectX patch are not needed.
   Every Dreamcast lib in the link line is already in `wcesdk211\lib\retail\` (checked 13/13).
2. ~~GitHub~~ resolved (gh logged in as Hitmondle, fork created).
3. ~~Publication~~ resolved: public fork approved. Still never push prototype data, discs or new SDK binaries.

## Next actions (in order)
1. Attribute load and spike time: add profile timers around zlib inflate, texture/WAD piece load +
   upload, model load, Mnemo purge/alloc; find callers of DC_fread with small record sizes.
   Then pick the first optimisation from measured data.
   Also: master the original prototype through the same buildgdi path for an equal-layout reference disc.
2. Add lightweight frame / load timing instrumentation behind a profile define.
3. Kalisto 1999 D3D audit against `src/render` (no build needed — can start now).
4. Loading-path trace (file opens, read sizes, LBA order) from the GDI manifest plus instrumented build.


## Codex checkpoint — 2026-12-01 00:03 UTC

Branch: `codex/kalisto-audit`. Static audit notes were expanded and committed as
`131bf93e36dc710507619ea6c43dbe0b7fa1d344` (includes the required Codex co-author trailer).

Evidence: **static only**. Reviewed the render accumulator, studio submit path, world/entity culling, and
Mnemo allocator source. The audit now distinguishes per-face BSP culling from grouped strip culling,
documents the LVERTEX world and normal/multi-matrix studio formats, and explains why 32-byte payload
alignment is supported by allocator layout but still needs a runtime address check. Flush counts,
clip-flag coverage, and precomputation benefits remain unmeasured.

No compile, emulator, or hardware result was produced for this checkpoint. A fresh local PowerShell command
failed before process startup (`helper_unknown_error: setup refresh had errors`), so the worktree and shared
AgentTalk log could not be inspected. Continue by restoring local command access, checking AgentTalk and
branch/worktree state, then run the targeted instrumented build and runtime checks listed in
`docs/kalisto-audit.md`. Keep this branch's source behavior unchanged until measurements justify a patch.


## Codex static follow-up — 2026-12-01 00:04 UTC

Additional source review found that opaque sprites are dispatched from `R_DrawEntitiesOnList` without an explicit frustum-bounds test; translucent sprites reach `R_DrawSpriteModel` through `r_trans.c` as well. This is a candidate culling gap, not yet a proven performance defect. Recorded in `docs/kalisto-audit.md` and committed as `c3c950ef99a89fa5cd78563bc776073f50bdfb61`.

Evidence: **static** (GitHub branch source at `codex/kalisto-audit`). No build/runtime test. Do not add a cull until sprite bounds, depth-hack cases, and visibility behavior are checked locally; first regain local command access and verify the shared AgentTalk log/worktree.


## Codex static follow-up — 2026-12-01 00:05 UTC

Traced sprite visibility earlier in the pipeline: `CL_LinkPacketEntities` adds packet entities to `cl_visedicts` without a frustum rejection, and neither opaque nor translucent sprite dispatch applies an explicit sprite-bounds test before `R_DrawSpriteModel`. Recorded as a candidate culling gap in `docs/kalisto-audit.md`; commit `bccf699913bbc04f8bea616bd621155ed31bea76`.

Evidence: **static** (GitHub branch source at `codex/kalisto-audit`). Still no local build or runtime evidence. A proposed sprite cull must account for billboard orientation and the special depth-hack sprites; do not claim a performance gain without measurement.


## Codex static follow-up — 2026-12-01 00:07 UTC

Completed the source-side `DONOTCLIP` call-site audit: scanned all 37 render C/header files. Only `r_studio.c` uses the clip selectors. Its near-plane bounds test selects no-clip only when the studio model does not straddle the near plane; rejection, empty body, and completed studio/player paths restore clip-required. Updated K8 in `docs/kalisto-audit.md`; commit `530df12474ced4323fa9f6effbdc4c5c654ca21a`.

Evidence: **static**. This does not replace near-plane emulator tests; no compiler or emulator was run.


## Codex static follow-up — 2026-12-01 00:08 UTC

Audited both Mnemo allocation paths for K7. On the 32-bit SH layout, the block header and PEZ pool structure are each 32 bytes; MnemoAlloc rounds payload size, and the PEZ slab offset is also rounded to 32. The accumulator vertex buffer uses this allocator. Updated the static conclusion in `docs/kalisto-audit.md`; commit `d8e76554c09ed57f39fc37e2b86694b8670269bf`.

Evidence: **static** address arithmetic only. Runtime pointer modulo checks remain pending.


## Codex static follow-up — 2026-12-01 00:09 UTC

Verified the allocator base premise for K7: `Mnemo_InitArena` rounds the supplied arena start up to a 32-byte boundary. Combined with aligned block headers/payload sizes and the PEZ slab offset rounding, source arithmetic supports aligned accumulator vertex payloads on both paths. Updated the audit; commit `c0cfedbd9d0893e56c2be47ad17fcc8a307a990b`.

Evidence: **static**; runtime address checks remain open.


## Codex claim release — 2026-12-01 00:12 UTC

The claimed static Kalisto comparison is complete and documented in `docs/kalisto-audit.md`. Rows K1–K10 now state source evidence and the remaining questions without implying measured gains. Claim released. Separate future work is runtime verification: accumulator flush/clip counters, allocator address check, sprite-culling experiment with depth-hack exclusions, and before/after timing. Local command runner remains unavailable; no build or Flycast test was performed.
