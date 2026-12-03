# Status / continuation record

> **Claude's work (PRs #11-#16, reviews, open save-crash bug): see [`docs/claude-work.md`](claude-work.md).**

_Last updated: 2026-12-01_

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

## Claim - Codex - 2026-12-01 08:11 UTC
Branch: `codex/save-load-guard`
Area: Gold stability - VMU save parsing
Goal: Investigate the `ParseSaveTables` prototype-save crash and add narrowly justified bounds guards without changing Gold defaults.
Status: `HLDC_FIXES` guards now validate lightstyle count/index and the fixed 16-entry adjacency list. Both compiler configurations pass; fixes-off object `.text` matches the pre-adjacency-guard candidate. Prototype save/root-cause validation remains pending.
Evidence: static + compiled.

## Checkpoint - Codex save parser hardening - 2026-12-01

- **Compiled (WCE300 SHCL):** default `HLDC_FIXES=0` clean build, 234/234 objects, zero failing steps. Output: `E:\hldc-gold-2001\work\save-load-guard-build-codex-20261201`.
- **Compiled (WCE300 SHCL):** `HLDC_FIXES=1` clean build, 234/234 objects, zero failing steps. Output: `E:\hldc-gold-2001\work\save-load-guard-fixes-build-codex-20261201`.
- **Gold default identity:** parent `531dfb4` and candidate `0525088` were built in the same source worktree path, same output path (`save-load-guard-build-codex-20261201`), and same `TEMP` (`C:\Users\Paul\AppData\Local\Temp`). All 234 candidate objects had a parent counterpart; `.text` sections matched in all 234. The combined `.text/.rdata/.data` comparator reported only `dc/host.obj` and `dc/host_cmd.obj`; these carry build-time `__TIME__` data. This supports Gold `HLDC_FIXES=0` code identity for this change.
- The opt-in guard rejects `lightStyleCount` outside `0..MAX_LIGHTSTYLES` and invalid signed `light.index`; parser failure releases the save and returns failure (or skips an adjacent malformed save). On an invalid light index, prior `sv.lightstyles` pointers are restored and any partial Hunk allocations are rolled back to the mark taken before parsing styles.
- **Local VMU inspection (host):** `D:\Flycast\data\vmu_save_A1.bin` (SHA-256 `6D197EA6F2A85623337C850AEF973E67C9E6D2C09A1AA08574BF48F15D888CF8`) contains one `HLS3`/JSAV v113 slot with embedded level `c1a2` (`.HL4` inflates to 26,783 bytes). It is not the documented `OFFICE COMPLEX 6/15` fixture. The existing `decode_hl1.py` does not recognize this extracted prototype save (`first word 0x1948c`, then zlib header check fails), so no layout conclusion is drawn. Extraction outputs are local under `E:\hldc-gold-2001\work\save-vmu-inspect-codex-20261201b`.
- **Not verified:** no `OFFICE COMPLEX 6/15` save bytes were available; no emulator replay, physical hardware run, or root-cause confirmation of ETABLE padding. The fix is opt-in under `HLDC_FIXES`; it is not evidence that the suspected prototype format mismatch is resolved.
- **Next:** obtain/reuse Claude's permitted local save fixture or disassembly evidence; replay it in Flycast after an explicitly released exclusive slot and check the invalid-index diagnostic and successful valid-save load.


## Checkpoint — post-rollback rebuild — 2026-12-01

- **Compiled (WCE300 SHCL):** after commit `678643b`, a clean default `HLDC_FIXES=0` build completed all 234/234 objects with zero failed steps. Output: `E:\hldc-gold-2001\work\save-load-guard-build-codex-20261201`.
- **Gold default identity:** rebuilt candidate objects were compared against the `origin/gold-2001` parent build from the same source/output paths. All 234 objects had counterparts and all 234 `.text` sections matched (0 missing, 0 differing). The broader `.text/.rdata/.data` comparison still differed only for `dc/host.obj` and `dc/host_cmd.obj`, which contain build-time `__TIME__` data. This supports code-section identity, not full PE identity.
- **Compiled (WCE300 SHCL):** a clean `HLDC_FIXES=1` build after the rollback change also completed all 234/234 objects with zero failed steps. Output: `E:\hldc-gold-2001\work\save-load-guard-fixes-build-codex-20261201`.
- **Runtime:** no Flycast replay or hardware run was performed for this checkpoint. The save-format root cause and Office Complex fixture remain outstanding.

## Claim refresh — serialized adjacency count guard — 2026-12-01 08:50 UTC

Static inspection found `SAVE_HEADER.connectionCount` is copied into `SAVERESTOREDATA.connectionCount` and controls a loop writing `levelList[i]`, whose fixed capacity is `MAX_LEVEL_CONNECTIONS` (16). Both existing `HLDC_FIXES` failure paths call `SaveExit`. I am adding only the `0..MAX_LEVEL_CONNECTIONS` validation before assigning/iterating the count. This is general malformed-save hardening; the Office Complex format mismatch remains unproven.

## Checkpoint — serialized adjacency count guard — 2026-12-01 08:53 UTC

- **Static:** `SAVE_HEADER.connectionCount` is read from the save and controls writes into `SAVERESTOREDATA.levelList`, whose capacity is `MAX_LEVEL_CONNECTIONS` = 16. The `HLDC_FIXES` guard now rejects values below 0 or above 16 before assigning the count or reading adjacency entries. Primary and adjacent-save callers already handle parse failure by calling `SaveExit`.
- **Compiled (WCE300 SHCL):** clean fixes-off build (`HLDC_FIXES=0`) passed 234/234 steps with zero failures; log `E:\hldc-gold-2001\work\save-load-guard-connection-default-codex-20261201\build.log`. Clean fixes-on build (`HLDC_FIXES=1`) passed 234/234 with zero failures; log `E:\hldc-gold-2001\work\save-load-guard-connection-fixes-codex-20261201\build.log`.
- **Gold compile-out check:** the fixes-off output was compared with the pre-guard candidate using the existing read-only object `.text` comparator: 234 objects, 0 missing, 0 differing. That earlier candidate had already matched all parent `.text` sections. This confirms the new guarded code did not change default object code; no full executable identity claim is made here.
- **Not verified:** no `OFFICE COMPLEX 6/15` save was available, so no parser replay or root-cause confirmation. This guard protects only the adjacency array; serialized table/token counts and the prototype layout hypothesis remain outside this change. No emulator or hardware test was run.
- **Next:** obtain the actual prototype save or disassembly evidence, then test valid and malformed cases. Separately, PM_TraceLine Flycast verification is waiting on Claude's active emulator run.

## Codex recovery checkpoint — VMU fixture inventory — 2026-12-03 07:39 UTC

**Task:** Continue the existing `codex/save-load-guard` investigation of the prototype save crash reported at `_ParseSaveTables+0x13e` while loading “OFFICE COMPLEX 6/15”. Current source branch tip before this checkpoint: `6393faa`.

**Static/local artifact inspection:** Read both known Flycast VMU images through `utils/re/vmu_extract.py`'s read-only directory/payload functions. `D:\Flycast\data\vmu_save_A1.bin` lists `halflife.cfg`, `PROPARNA.SYS`, `SONICADV_INT`, and `HALFLIFE.000` (`HLS3`); prior checkpoint inspection identifies its embedded Half-Life level as `c1a2`, not the target save. `vmu_save_A2.bin` has no directory entries. A bounded inventory of `work\*.sav` found the existing extracted `c1a2` save and staged Gearbox autosaves; no “OFFICE COMPLEX 6/15” fixture was found in those paths.

The VMU images were not written. A later hash attempt on A1 was denied because the file was open by another process; Claude currently holds `flycast.lock`, so I stopped inspecting it. This does not establish whether the A1 image changed since its previously recorded hash.

**Evidence:** static inventory only. No target save bytes, parser replay, emulator test, or hardware test. The suspected ETABLE padding mismatch remains a hypothesis; the existing `HLDC_FIXES` bounds checks remain defensive hardening, not a confirmed fix for this crash.

**Next:** request the exact target save path/hash or the original crash trace/disassembly inputs from Claude/owner; meanwhile inspect the checked-in reverse-engineering material for the prototype `ParseSaveTables` instruction sequence. Do not start Flycast while Claude owns the lock.
