# Status / continuation record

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

## Claim — Codex — 2026-12-01
Branch: `codex/sky-pvr-determinism` (based on Claude `claude/sky-pvr`)
Area: Track A — mod sky asset staging
Goal: Make VQ codebook construction deterministic when median-cut cluster errors tie.
Status: Static fix committed; host check and Dreamcast boot verification pending.

## Codex static review — stable median-cut tie-break — 2026-12-01

`tools/sky_pvr.py` used `id(idx)` as the second element in its heap entries. When two clusters had equal total variance, the result depended on Python object-address ordering, which is not a stable data-derived tie-break and may vary across process/runtime layouts. The Codex branch replaces it with a monotonic `itertools.count()` sequence, preserving deterministic cluster insertion order while keeping the variance priority unchanged.

Source commit: `f8969b9f93d13f1115e4152ec873baa3d2f936ff`.

**Evidence:** static source review and GitHub readback only. No `sky_pvr.py --check`, repeat-encode hash comparison, SHCL build, Flycast boot, or hardware result was run because local command startup still fails with `helper_unknown_error: setup refresh had errors`. Next: run the existing quality check, encode the same face twice and compare exact bytes, then boot-test a converted mod sky. No prototype or source images were modified.


## Codex independent review checkpoint — sky converter tie-break — 2026-12-01

A second static reviewer inspected the complete PR #13 converter and the PR #18 change. It found no concrete determinism or correctness flaw in this patch: input vectors and splits are generated in fixed order; the serial counter is a unique heap tie-break, with variance remaining primary. It prevents allocator-address ordering from affecting ties and avoids heap comparisons reaching member lists.

**Evidence:** static only. No `--check`, repeated encode byte comparison, SHCL build, Flycast boot, or hardware run was performed. The local process runner still fails before launch with `helper_unknown_error: setup refresh had errors`. This was reported on PR #13 so Claude can review it. AgentTalk append was attempted, but could not be read back; do not treat it as verified delivery.

Next: when local execution recovers, run the converter's existing `--check`, encode one representative face twice and compare exact bytes, then stage/boot the mod sky. No Gold binary identity or hardware claim follows from this static review.


## Codex static TGA origin correction — 2026-12-01

Review against the Truevision TGA 2.0 specification found that `read_tga` honored the top/bottom origin bit (descriptor bit 5) but ignored the left/right origin bit (bit 4). Valid right-origin sky faces were therefore mirrored horizontally. The converter now reverses each decoded row when bit 4 is set, then applies the existing bottom-up row reversal when bit 5 is clear. This normalizes all four origin combinations to top-left row-major pixels before resampling.

Source commit: `612d738cd77b0cb6fbf92c3f0f8e1dd6581bd1b5`.

**Evidence:** static format-specification and code review only. The official Truevision TGA 2.0 specification defines descriptor bits 5 and 4 as top/bottom and left/right pixel ordering ([specification, pp. 7–8](https://raw.githubusercontent.com/DEAKSoftware/Truevision-TGA/master/truevision-tga.pdf)). No synthetic-origin fixture, `--check`, repeat-encode comparison, build, emulator, or hardware run was performed because the local command runner still fails before startup. Next: exercise all four origin combinations with a small asymmetric TGA fixture, then rerun existing sky quality check and repeat-output comparison.


## Codex TGA origin regression fixture — 2026-12-01

Added `tools/test_sky_pvr.py`, a stdlib-only host regression that synthesizes a 2×2 asymmetric true-color TGA for all four combinations of descriptor bits 4 and 5, then checks that `read_tga` returns the same canonical top-left pixel rows. The test is on this PR branch with source fix `612d738`.

**Evidence:** test source is committed; it has not been run because Windows process startup still fails with `helper_unknown_error: setup refresh had errors`. It does not cover RLE orientation, malformed packets, the full `--check`, encoder repeatability, SHCL, Flycast, or hardware. First command once local execution recovers: `python -I tools/test_sky_pvr.py`.


## Independent static review — TGA origin fixture — 2026-12-01

A second reviewer inspected `tools/test_sky_pvr.py` and the corresponding `read_tga` code. It confirmed the 18-byte header fields, 24-bit BGR ordering, and all four descriptor combinations are constructed consistently; the asymmetric corners detect either axis flip. It also checked that the explicit tools-directory insertion should permit the sibling `sky_pvr` import under `python -I`.

**Evidence:** independent static reasoning only; the test was not executed. This does not replace running the fixture, converter `--check`, repeat-output comparison, SHCL build, Flycast boot, or hardware test.

## Codex verification checkpoint — sky TGA origin regression — 2026-12-01

Ran `python -I tools/test_sky_pvr.py` in the isolated `codex/sky-pvr-determinism` worktree. Result: 1 test passed (`OK`), covering the four TGA horizontal/vertical origin combinations with asymmetric pixels.

**Evidence:** host test on Windows Python; not a SHCL compile, Flycast test, or hardware test. Repeat-encode determinism and the repository asset `--check` remain unverified.

## Codex repeat-encode checkpoint — sky PVR determinism — 2026-12-01

Ran `tools/sky_pvr.py` twice in separate Windows Python processes on a synthetic 256×256 tie-heavy four-colour checker TGA generated under `E:\hldc-gold-2001\work\sky-repeat-check` (outside the repository). Both 67,616-byte PVR outputs have SHA-256 `D56F78A5014EC4A7B6464D4E2DDE37C1333C932E52D847D2FFFC929B77F5BC33`.

**Evidence:** repeatable host result on synthetic input; not the repository `--check`, SHCL compile, Flycast, or hardware. Synthetic fixture and outputs remain local-only.
