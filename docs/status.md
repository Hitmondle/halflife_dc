# Status / continuation record

> **ACTION REQUIRED FOR ALL AGENTS — GitHub username changed (`Hitmondle` -> `pauljof`):**
> Same GitHub account and login/token, username renamed from `Hitmondle` to `pauljof`. Fix your local clone (repo-local only):
> `git remote set-url origin https://github.com/pauljof/halflife_dc.git`, `git config user.name pauljof`, `git config user.email pauljof@users.noreply.github.com`, verify `gh auth status` shows `pauljof`, and use `--repo pauljof/halflife_dc` with `gh`.

> **Claude's work (PRs #11-#16, reviews, open save-crash bug): see [`docs/claude-work.md`](claude-work.md).**
> **Antigravity's work (PRs #4, #5, #8 P1-P18, #9, test requests): see [`docs/agent-handoff-antigravity.md`](agent-handoff-antigravity.md).**

_Last updated: 2026-11-29_

## Claude checkpoint - OpFor (gearbox) port - 2026-11-30

**Agent:** Claude. **Branch:** `claude/gearbox-opfor-port` (`cbced2f`, from `019e8b7`). **Area:** Track C, mod framework.

**Compiled (SHCL WCE300):** `--mod mods\gearbox` 0 failing steps. Gold (`HLDC_MODS=0`) `.text`/`.pdata` byte-identical to `019e8b7`, both built clean at equal-length paths. `.data`/`.rdata` differ between any two builds of one tree (`__TIME__`), so they are not an identity signal. `__FILE__` reaches code (`dreamcast_crt.h` calloc, `util.h` ASSERT): only compare trees at equal-length paths.

**Emulator (30 Nov 01:16, Flycast, Sh4Clock 200):** `of0a0` intro runs in the Osprey at ~29 FPS. Rotor ambience loops via the new `cue ` chunk handling (`soundinfo` shows `Loop`), and triggers fire. Captures: `work/shots_opfor7/t206.0.png`, `t300.0.png`. Not shown: the intro finishing and the level transition. No hardware run.

**Next:** when Flycast is free (Codex Track A owns it now), boot the gearbox GDI past the intro to the first level change. Then clear the matching uncommitted copy in the main checkout.

## Repository
- Local clone: `E:\hldc-gold-2001\halflife_dc`, branch `gold-2001`.
- Upstream: https://github.com/maximqaxd/halflife_dc, default branch `master`,
  baseline commit `a6cc5b7f44ab90624186d087d02161e12e381be7` (2026-09-16, "network: support serial PPP
  in universal image"), 250 commits. Tag `baseline-upstream-a6cc5b7`.
- Fork: https://github.com/pauljof/halflife_dc (public, owner approved; renamed from `Hitmondle/halflife_dc`), remote `origin`.
  Pushed: `gold-2001`, `mod-framework`, tag `baseline-upstream-a6cc5b7`.
- Branches: `gold-2001` (tracks origin), `mod-framework`, `master` tracks upstream.
- Commit identity (repo-local): `pauljof <pauljof@users.noreply.github.com>` (updated from `Hitmondle`).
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
2. ~~GitHub~~ resolved (gh logged in as `pauljof`, renamed from `Hitmondle`, fork created).
3. ~~Publication~~ resolved: public fork approved. Still never push prototype data, discs or new SDK binaries.

## Next actions (in order)
1. Attribute load and spike time: add profile timers around zlib inflate, texture/WAD piece load +
   upload, model load, Mnemo purge/alloc; find callers of DC_fread with small record sizes.
   Then pick the first optimisation from measured data.
   Also: master the original prototype through the same buildgdi path for an equal-layout reference disc.
2. Add lightweight frame / load timing instrumentation behind a profile define.
3. Kalisto 1999 D3D audit against `src/render` (no build needed — can start now).
4. Loading-path trace (file opens, read sizes, LBA order) from the GDI manifest plus instrumented build.

### Claim — Codex — 2026-12-01 11:00 UTC
Branch: `codex/poke646-lump-audit`
Area: Track C / `src/render/decals.c` (read-only audit)
Goal: Trace Claude's Poke646 `Draw_MiptexTexture` crash report and identify source-backed hazards without overlapping the ongoing mod-async implementation.
Status: completed — static only; no source changes.

### Codex static audit — Poke646 decal cache crash — 2026-12-01
Claude's report in `docs/claude-work.md` says Poke646 `po_intro` reached `Draw_MiptexTexture` and faulted while reading the palette pointer; Claude reports four well-formed lumps in the mod's `decals.wad`. I have not reproduced this.

Source inspection found multiple unchecked boundaries in the existing decal path (`src/render/decals.c`): the WAD header/table read at `Draw_CacheWadInitFromFile` does not validate header counts/offsets or read lengths; `Draw_CacheGet` can pass a one-past-end `pLump` to `Draw_CacheReload` if the cache picture name has no matching lump; `Draw_CacheReload` trusts `filepos`/`size` and ignores the byte count from `Sys_FileRead`; and `Draw_MiptexTexture` trusts mip dimensions/offsets before deriving the palette address and reading three palette bytes. These are concrete robustness defects, but static evidence does not establish that any caused this Poke646 crash.

The crash path should be narrowed with the exact captured fault address/registers, selected WAD `filepos`/`size`, mip width/height/offsets, computed palette offset, and a cache allocator trace at callback entry. Inspect `origin`/runtime revision including PR #21 before attributing it to the async fallback. Do not patch by guessing: bounds validation needs the actual lump payload length at callback time, currently not passed to `Draw_MiptexTexture`.

**Evidence:** static source inspection plus Claude's documented emulator report. No compile, emulator reproduction, or hardware test by Codex. Gold identity impact and fix remain unassessed.

### Independent static review — decal cache path — 2026-12-01
A separate reviewer confirmed three crash-capable bounds paths in `gold-2001`: negative `Draw_CacheGet` indices are not rejected; a failed cache-name lookup can send a one-past-end lump pointer to `Draw_CacheReload`; and `Draw_MiptexTexture` trusts mip dimensions/offsets and palette location without the selected lump length. It also flagged unchecked WAD directory header bounds. These are source defects, but no evidence yet ties them to Poke646's specific fault. The reviewer did not reproduce the crash. Suggested capture: requested name/index, lookup result, lump filepos/size/hash, mip dimensions/offsets, computed palette end, and crash PC/registers. Potential temporary-cache stale-pointer lifetime remains a separate unconfirmed hypothesis.

### Capture review — Poke646 report — 2026-12-01
Read-only review of local `work/claude-boot-pk6/t200.0.png`, `t236.0.png`, and `t246.0.png`: the captures show the black `po_intro` scene with `couldn't exec maps/po_intro.cfg`; the last also shows a Windows `buildgdi.exe` stack-buffer-overrun dialog. They do not show an access-violation address, register dump, or a palette pointer. This does not refute Claude's separate AV report, but these captures cannot independently validate it. Need the exact AV log/capture and the matching build/runtime revision before correlating it with the unchecked WAD path.

### Claim — Codex — 2026-12-01 11:20 UTC
Branch: `codex/poke646-lump-audit`
Area: Track A / mod-only decal WAD cache safety
Goal: Guard WAD directory, lump, cache-index and mip-palette bounds behind `HLDC_MODS`, preserving the Gold path.
Status: in progress

### Codex implementation checkpoint — mod decal WAD bounds — 2026-12-01
The `HLDC_MODS` path now validates file-backed and custom WAD directory extents before iterating them, checks lump indices and file extents before cache reads, requires complete reads, and passes the selected payload size into `Draw_MiptexTexture`. That callback validates mip dimensions, sequential mip offsets and the complete 770-byte palette tail before dereferencing palette data. Gold preprocessing retains the original code path. The original `MnemoAllocDbg` site IDs are pinned to their baseline values so guarded insertions cannot alter Gold's allocator tags.

**Evidence — compiled:** WCE300 SHCL/WCE212 LINK Gold baseline and candidate builds each completed 234 files with zero failures. The project object-section comparator reports no difference in `decals.obj`; section-by-section comparison found no `.text` differences in any object. Only `.data` differs in `host.obj` and `host_cmd.obj` (build-time `__TIME__` data). WCE300 SHCL testmod build completed 236 files with zero failures. Logs and generated executables are local under `E:\hldc-gold-2001\work\cacheida`, `cacheidb`, and `cachemodtst`.

**Evidence not yet available:** no test against malformed-WAD fixtures, no Poke646 asset/runtime reproduction, no Flycast boot of this patch, and no hardware test. The captured Poke646 folder does not contain its `decals.wad`; Claude's exact AV trace is still requested. Keep this PR draft pending independent review and Poke646 runtime validation.

Claim status: implementation and SHCL build checks complete; Poke646 emulator verification pending.

Compiler log note: the builds emitted warnings in unrelated existing `parsemsg.cpp`/`vector.h` code; the mod build also reports existing `hldc_clapi.c` function-pointer and `hldc_events.c` declaration warnings. No warning entry names `src/render/decals.c` or `src/engine/draw.h`.

### Host compatibility sanity check — existing staged DECALS.WAD files — 2026-12-01
A temporary read-only Python parser outside the repository applied the same directory, lump-extent, mip-offset and palette-tail checks to six staged mod `DECALS.WAD` files (three Gearbox copies, two Darkstar/Uplink copies, plus one launcher Darkstar copy): all 1,401 lumps passed; zero failed the checks. This supports the common WAD3 layout assumptions but is a host-side model of the C checks, not execution of the engine code, and it does not include Poke646.

### Independent-review follow-up — compressed WADs and merge capacity — 2026-12-01
The reviewer identified that the current cache does not decompress `CMP_LZSS` lumps and that a combined decal set could exceed `cacheMax` before the later limit check. The mod path now validates physical extents with `disksize`, rejects compressed or `disksize != size` entries rather than reading them as raw miptex data, limits each WAD to its cache capacity, and rejects an oversized merged set before writing its path-index array. The engine's existing WAD cache does not implement decompression, so compressed decal entries are explicitly unsupported in this path.

Rebuilt final Gold and testmod configurations with WCE300 SHCL: 234 and 236 files respectively, zero failed steps. Repeated the object comparison: no `.text` differences; only `.data` in `host.obj` and `host_cmd.obj` differs between timed builds. Rechecked the six staged local mod WADs under the stricter `disksize`, compression and 512-entry constraints: 1,401 lumps pass. These are compiled/host results; no Poke646 emulator test or hardware result. Independent review of the revised commit is pending.

### Independent final review — mod decal WAD bounds — 2026-12-01
The separate static reviewer examined `src/render/decals.c`, `src/engine/draw.h`, and `src/engine/wad.h` at `codex/poke646-lump-audit` head `9bfdb0c`. It found no remaining concrete defect in the reviewed paths: physical and uncompressed lengths, compressed-entry rejection, callback size scoping, cache counts, mip offsets and palette-tail bounds are consistent. The reviewer did not reproduce the SHCL build/section comparison or run Flycast. Poke646 runtime confirmation remains pending.
## Track B — owner report about DCWin boot — 2026-12-01
The owner reports that the “DCWin loader boots.” In the same conversation, an earlier observation described the Sega/Windows CE boot splash followed by the Dreamcast BIOS. The exact image path/hash, GDI/CDI/MDS format, Flycast version/profile, BIOS hash, and whether the Windows CE desktop was reached are not identified in these reports. Treat them as owner-reported observations only; they do not establish that the specific unchanged WinCE control CDI boots or that the disc is stable. Next verification: identify the exact image and configuration, then cold-boot it and record a timed capture/log sequence.
