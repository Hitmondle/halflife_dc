# Current checkpoint - Codex - 2026-12-01 09:42 UTC

**Claim:** Track A GetSpritePointer verification - released. **Local branch:** `codex/verify-getsprite-reload`. **Published branch:** `codex/getsprite-verify-checkpoint`; draft PR #17 to `codex/mod-client-commands` is mergeable.

- **Compiled (SHCL):** Clean Gold builds at parent `71ea432` and candidate `53a815f`. Verified equal inventories of 234 `.obj` files. Claude's `tools/obj_sections_diff.py` (reviewed from `claude/studio-stream` commit `b47fcf1`) and a grouped section-hash check found zero `.text` object differences. `.rdata` differs in 67 objects and `.data` in 32; the combined non-debug diff lists 98 objects. This per-object `.text` result is the primary code-generation evidence. The linked PE `.text` also matched in the controlled same-path pair (SHA-256 `9fd50d765eb52c28661ba4d3ddcd9ef561f6c80039d1b516bfa6a44d26148600`), but build-time COMDAT ordering can affect linked section layout, so that hash is supplementary and does not establish whole-executable identity. `.pdata` also matched; `.rdata` and `.data` differ.
- **Compiled (SHCL):** `python -I tools\build_dc.py --mod mods\testmod --out E:\hldc-gold-2001\work\verify-getsprite-53a815f-mod` exited 0 with 0 failing steps. It reports 25/27 client, 1/102 engine and 92/93 game files compiled. No GDI staging occurred in this successful build.
- **Emulator:** Booted `D:\TGPATCH\disc.gdi` in `D:\Flycast\flycast.exe`; `Sh4Clock=200`, `UseReios=no`, `maple_sdl_keyboard=1`, BIOS SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`, GDI descriptor SHA-256 `B26280E09A32C27D12ECAB2F4B5AAAE054D8A87FDA8B1E28A8362256315C2FC1`. After entering `map t0a0`, map load stats changed from 6.55 s to 4.38 s; the reopened console again showed `TESTMOD GetSpritePointer: PASS handle 6` and `TESTMOD client command: PASS`. Capture: `E:\hldc-gold-2001\work\codex-getsprite-reload-run\reload-console.png`, SHA-256 `14F3468CCF82AB4665AB80D7184B6E838A80324E084DC0A5BEA730CE93719657`. Emulator evidence only for those checks after the map reload; no hardware claim. An old system error dialog from the earlier stopped `buildgdi.exe` crash was obscuring Flycast input; it was dismissed, and Flycast exited cleanly after the run.
- **Failed staging attempt:** Earlier `--gdi` run exhausted E: while `buildgdi.exe` wrote a partial track, followed by its stack-buffer-overrun dialog. Only the exact partial generated track under `work` was removed. Prototype remained read-only. Do not retry until disk capacity is restored and the staging fault is understood.
- **Next:** resume PM_TraceLine emulator verification when Flycast is released; PR #7 remains inconclusive. Track B CDI control remains open; GDI desktop evidence does not establish CDI boot.

---
# Status / continuation record

_Last updated: 2026-11-30_

## Resume here — GetSpritePointer Gold isolation and WinCE CD control

**Static, 30 November 2026.** Reviewed published Grok tip `b25eb90` against the pre-sprite mod branch at `71ea432`. The engine table member was guarded, but the renderer compiled `SPR_GetModel` unconditionally. Its insertion also shifted the `__LINE__` passed to the allocator in `SPR_Init`. This branch guards the declaration and puts the guarded definition after the last existing renderer function. The preceding renderer source matches `71ea432` exactly.

**Compiled, local Windows SHCL.** Clean default Gold builds of `71ea432` and `942cdda` each compiled 234 files with zero failing steps. Compared the raw PE `.text` section bytes of both linked `halflife_dc.exe` files. Both are 1,483,776 bytes, byte-identical, SHA-256 `5eb94f8b9cb034eb5d736a9cfac45b3d88ef8e481adb620b55dc3cb74f52ecfd`. Build logs are under `E:\hldc-gold-2001\work\verify-<revision>\obj\WCESH4Rel\build.log`. The main checkout contains local modifications. Its object database did not resolve `226b373`.

**Testmod compiled and staged.** Clean SHCL testmod build completed with zero failing steps and produced `E:\hldc-gold-2001\work\gdi-sprite-942cdda\disc.gdi`.

**Emulator, partial.** Flycast `v2.7-1-g44e4c7b50` with `Sh4Clock = 200` and `UseReios = no` reached Press Start and the main menu with New Game selected. Local captures are `work/boot-sprite-942cdda/t040.0.png` and `t075.0.png`. The window repeatedly lost foreground focus during automated input.

**Emulator, initial Hazard Course load.** Flycast console shows GetSpritePointer PASS (handle 6), client command PASS, event PASS, event_api PASS and clapi PASS on `maps/t0a0.bsp`. Captures are `work/boot-sprite-942cdda/console.png` and `console-up.png`. Reload evidence is pending because automated input lost foreground focus again.

**Parallel handoff for Qwen via Atomic Agent, Claude and Grok.** Qwen can locate the mastering checkpoint and candidate image metadata. Claude can review the WinCE control build and prior CD-R handoff. Grok can review PM_TraceLine and prediction-state requirements on a separate branch. Codex owns local SHCL and Flycast verification, including the Hazard Course reload and DCWin control. Share findings here and keep disc images local.

1. Repeat Hazard Course after reload. In Hazard Course capture the GetSpritePointer, client command and event PASS lines, reload once and capture them again before starting PM_TraceLine. The in-map checks and hardware verification remain pending.
2. For CD-R, the previous handoff reports that substituted content booted on GD layout and the corrected CDI returned to the system menu. Cold-boot the DCWin control CDI using the same BIOS and reference profile first. The upstream script is `toolchain/make-disc.ps1 -Cdi`. Give it a fresh dedicated output directory because it recursively removes its output directory. Record the Flycast version, BIOS and image hashes, formats, track sector counts and observed screens for the control and HL candidate. Defer further compression and burns.

## Previous — GetSpritePointer, 30 November 2026

Marker: branch `grok/get-sprite-pointer`, based on `codex/mod-client-commands` (`71ea432`).
Agent: **Grok** (xAI).

`GetSpritePointer` is wired into `cl_enginefunc_t` for `HLDC_MODS` builds:

- `src/render/cl_draw.c` — `SPR_GetModel(HSPRITE_t)` uses `SPR_Get` so a successful lookup
  refreshes `lastSpawnCount` (sprite handle lifetime across level changes / `SPR_UnloadStale`).
  Invalid handles (0, out of range, empty slot) return NULL.
- `src/engine/cdll_int.h` — new member after `GetFirstCvarPtr`.
- `src/engine/hldc_clapi.c` — table fill points at `SPR_GetModel`.
- `mods/testmod/cl_dlls/hldc_testmod_events.cpp` — `hldc_test_args` now loads
  `sprites/640hud1.spr`, checks the model pointer, and rejects invalid handles; prints
  `TESTMOD GetSpritePointer: PASS|FAIL`.

Gold builds (`HLDC_MODS=0`) still never see the member or the adapter file.

**Verified on host:** static review only in this session (no SH-4 toolchain / Flycast here).
Preprocess identity with `HLDC_MODS=0` should hold (change is behind the same guard as prior
clapi members). Target clean-build + Flycast check of the new PASS line is still required.

**Next on the target build machine:**

1. Clean-build parent (`9dc7260` / prior) and this candidate with identical tools; compare
   Gold sections (`HLDC_MODS=0`). Then `python -I tools/build_dc.py --mod mods/testmod --gdi <tmpdir>`.
2. Boot in Flycast, Hazard Course, confirm `TESTMOD GetSpritePointer: PASS` and the existing
   `TESTMOD client command: PASS` / event markers. Reload once.
3. Continue with `PM_TraceLine` and prediction state restoration; exercise invalid handles and
   traces against map geometry in the test mod. Then reconcile outstanding full-tree OpFor work.

## Previous — SDK client commands and cvars, 30 November 2026

Marker: branch `codex/mod-client-commands`, based on the published mod disc staging commit
`9dc7260`. The implementation and the test mod are in the same commit as this entry.
This branch is independent of the missing local full-tree OpFor work mentioned below.

A source-built mod can register a client command, read the parsed arguments, register a cvar
and use the returned pointer, enumerate cvars, and set string and numeric values. The SDK
entry points and engine-specific decisions are in `docs/mod-protocols.md`.

**Verified on host:** compiled the affected production functions and test callback in an
isolated GNU C host harness using the DC parser and command dispatcher, with libc allocation
and inactive network calls. Dispatched the command from `mods/testmod/data/maps/t0a0.cfg`,
removed HUD commands and cvars, then repeated. Both passes printed
`TESTMOD client command: PASS`. A long printable value and the largest finite float also
passed AddressSanitizer and UndefinedBehaviorSanitizer checks (leak detection disabled).
All three mod staging tests passed. With includes elided and `HLDC_MODS=0`, the four changed
shared engine sources/headers preprocess to identical tokens versus `9dc7260`, including
the allocator diagnostic line number. The client adapter is already included only in mod builds.

**Next on the target build machine:**

1. Clean-build the parent and candidate Gold executables with identical tools and flags, and
   compare their sections. Then clean-build `python -I tools/build_dc.py --mod mods/testmod
   --gdi <temporary-output-dir>` (run the options on one line).
2. Boot that GDI in Flycast, enter Hazard Course, and check the console for
   `TESTMOD client command: PASS` alongside the existing event markers. Repeat after a
   reload. Neither SH-4 code generation nor emulator execution was checked here.
3. Continue with `GetSpritePointer` and sprite handle lifetime, then `PM_TraceLine` and
   prediction state restoration. Exercise invalid handles and traces against actual map
   geometry in the test mod before increasing the compatibility count. Reconcile the
   outstanding full-tree OpFor changes before touching that port.

## Previous checkpoint — disc staging, 30 November 2026

The latest published Gold commit inspected was `019e8b7`. It includes the mod client engine table.
`docs/mod-protocols.md` records the checks for that work. The older environment and task lists
below are historical. The supplied session notes end with a checklist to push full-tree work.
No such commit is on the published Gold branch at this checkpoint. Preserve any newer work
before integrating this branch. Do not reset a checkout containing uncommitted changes.

On `codex/mod-disc-staging`, the host-side mod disc builder now uses the same mod file precedence
as `COM_AddGameDirectory` and `COM_FindFileSearch` in `src/engine/eng_common.c`. A root WAD
inside a mounted mod PAK used to be treated as missing. A loose PC fallback could then hide
the mod textures. Conversely, a nested loose WAD or a sound inside an unmounted PAK could
prevent an actual dependency from being imported. Loose maps are now opened with their
original filename case. Only the winning version of each map contributes dependencies.

Host verification: `python -I tools/test_mod_staging.py` passes three synthetic BSP/PAK tests.
The two original failures were reproduced before the fix. The third checks loose map and
higher-numbered pack precedence. This change touches the mod staging step only.
To undo it after integration, revert the staging commit and its tests together.

Prototype verification in a separate workspace: the May 15 GDI manifest contains 738 files,
488,940,705 bytes. The disc EXE compares byte-for-byte equal to `RE/HALFLIFE_DC.EXE`
(SHA-1 `1efeb2564752d9d295ac0e423c7d604baa3a5d68`). No prototype files are part of this change.

### Next session

1. Locate the outstanding full-tree diff or its published branch before continuing the OpFor
   port. Keep it separate from the host staging change. The last checklist does not identify
   the affected mod/map, sound, or floor texture.
2. Reproduce the intro and first level transition on the affected build. Record map names,
   the ambient entity's sound path, and the floor texture and WAD actually selected. Compare
   a staged disc before/after the fix with identical inputs. A passing staging test does
   not establish playback, texture decoding or transition behaviour.
3. Clean-build Gold at the parent and candidate with identical WCE300 SHCL and WCE212 LINK
   settings in separate output directories. Compare whole EXEs first, then PE headers and
   sections if they differ. The prototype EXE check above is a different comparison.
   This session had no SH-4 compiler or Flycast installed and ran no target build or boot.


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
- Disc: `utils\\buildgdi.exe -rebuild` with only HALFLIFE_DC.EXE overlaid → `work\\gdi_baseline_ice\\`.
  Manifest diff: 737/738 files byte-identical, only the EXE differs, **but every file's LBA moved**, so
  load-time comparisons must use discs mastered the same way (or a mastering tool that keeps layout).
  `deploy/0winceos.bin` == prototype 0WINCEOS.BIN (sha1 ae80e36d…).
- **Emulator tested:** `tools/flycast_boot_test.ps1` → boots to the title screen ("Press Start") in Flycast.
  Gameplay not yet tested.

## Compiler resolved (2026-11-29)
- eMbedded Visual Tools 3.0 at `E:\\Microsoft eMbedded Tools\\EVC\\` (owner-installed). Tested SH-4 compilers:
  WCE211 12.00.8281 and WCE212 12.00.8370 (linker 6.01.8463) both ICE on the same 3 files.
  **WCE300 SHCL 12.01.0014 / LINK 6.20.8700 builds all 234 files at full /O2 with no errors.** Now the default.
  eVT 3.0 shipped in 2000, so it is a plausible June 2001 toolchain. eVC 4.0 (Downloads) not needed.
- WCE300 build vs original: .text 0x16A3CC vs 0x1677D0 (+0.5%), .rdata 0x1AC3E vs 0x1915D, .data virtual
  0x1BB9D5 vs 0x1ACAD9 (+60 KiB), new `.edata` 0x4B91 (exports; original has none, investigate:
  likely `__declspec(dllexport)` in sources, costs RAM). Same 7 imported DLLs. Subsystem 2.12.
- **Emulator tested:** `work\\gdi_baseline_wce300\\` boots to title screen in Flycast. This is the working
  baseline build (`obj\\WCE300Rel`). Gameplay not yet tested.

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
   to `E:\\hldc-gold-2001\\downloads\\vs6wce_iso\\`. Contains the generic Windows CE Toolkit for VC6:
   `VC60_WINCETK\\VCCE\\SETUP.EXE` and loose compilers at `VCCE\\WCE\\WCE211\\BIN\\` (SHCL.EXE, SHASM.EXE,
   C1_SH/C1XX_SH/CBE, LINK.EXE). **No file is Authenticode-signed**, so Claude does not run them; the owner
   runs the installer into `D:\\Visual Studio 6`. HPC/PsPC SDKs, VB toolkit and DirectX patch are not needed.
   Every Dreamcast lib in the link line is already in `wcesdk211\\lib\\retail\\` (checked 13/13).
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

## Handoff — Codex local verification follow-up — 30 November 2026

**Agent:** Codex. **Branch:** `codex/get-sprite-pointer-gold`. **Area:** Track A verification and Track B control boot.

### Track A

Gold SHCL section comparison and initial testmod Hazard Course checks are recorded above. Reload remains pending. Main repo checkout has unrelated uncommitted Gearbox port work. Do not reset or clean it.

### Track B

Control source is cloned at `E:\hldc-gold-2001\work\wince-control-src`; CMake build dir is `E:\hldc-gold-2001\work\wince-control-build`. Debian WSL has CMake 3.31.6, Ninja 1.12.1 and Wine 11.23. CMake configuration succeeded. `ninja gdi` fails on every vendored compiler invocation. Direct `wine .../cl.exe /nologo` initializes a new Wine prefix and emits missing RPC, Vulkan and EGL/OpenGL diagnostics. No object, OS image, GDI or CDI was verified. The Debian WSL filesystem returned `/usr/bin/tail: Input/output error` during later diagnostics. Windows has eVT WCE300 SHCL for the game build, but no Windows CMake/Ninja was found. Next diagnostic should check the vendored compiler under Windows directly, then inspect `tools/make-gdi.ps1` or the project’s supported Windows build route and configure with bundled Ninja if available. Keep all generated images under work and boot with the same BIOS/profile.

### Agent coordination

Human reports Qwen 3.5 9B is active on Track C. I queried Codex TUI sessions and GitHub branches. No Atomic/Qwen thread or `atomic/*` branch is visible through my connectors, and no Qwen-named handoff file was found under the project work area. No message was delivered to Qwen. Human-readable continuation is recorded here for Claude and Qwen to pick up.



## Codex checkpoint — WinCE control GDI — 30 November 2026

**Compiled:** WinCE Dreamcast control project configured with portable Windows CMake 4.4.4 and Ninja 1.13.2. Native build produced modules, ROM image and GDI. The control clone needed `utils/ip.bin`, supplied from the local HL repository to the isolated clone only.

**Emulator:** Flycast `v2.7-1-g44e4c7b50`, default BIOS hash `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`, Sh4Clock 200, Reios disabled. Control GDI reached the DCWin desktop at 75 seconds. GDI hash `6B7D6D8B646A5C10DCC1DE8E18E20FAEF0E7AFE417F253650AD41E6A519C250A`. Screenshot: `E:\hldc-gold-2001\work\boot-wince-control-gdi\t075.0.png`. This confirms the control GDI boot path in this Flycast setup. No CDI or hardware run.

**Next:** CDI tools are absent from expected `C:\dev\cdrtools` and `C:\dev\cdi4dc` paths. Check safe install/source options and master the control CDI, then compare the HL CD candidate. Also complete the pending testmod reload check. Full details are in `docs/agent-handoff-codex.md`.

## Codex GetSpritePointer PR checkpoint — 2026-12-01 09:42 UTC

Published the GetSprite verification follow-up on `codex/getsprite-verify-checkpoint`; draft PR [#17](https://github.com/Hitmondle/halflife_dc/pull/17) targets `codex/mod-client-commands` and GitHub reports `MERGEABLE`. PR includes the documented SHCL `.text` object comparison and Hazard Course markers repeated after reload. Hardware remains untested. The GetSprite verification claim is released; PM_TraceLine runtime verification is the next Codex action after Claude releases Flycast.
