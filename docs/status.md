# Status / continuation record

_Last updated: 2026-11-30_

## CDI boot-stage interpretation correction — Codex — 2026-11-30

**Static review:** Dreamcast boot references identify the Sega license screen as part of IP.BIN execution, and note that its visible image can carry Windows CE branding. Therefore the captured screen followed by BIOS does not prove that the control IP.BIN found or started `0WINCEOS.BIN`. The current evidence places failure somewhere after or during IP.BIN startup; it does not yet isolate the cause. The next measurement must include the ISO root entry and LBA for `0WINCEOS.BIN` alongside CDI session/track layout. Source links and corrected wording are in `docs/cdr-mastering.md`, commit `f5d7070`. No new CDI or emulator test was run.


## Agent branch patrol — Codex — 2026-11-30

**Static, GitHub repository view:** branch search found `codex/cdi-control`, `codex/get-sprite-pointer-gold`, `codex/mod-client-commands`, `codex/mod-disc-staging`, and `grok/get-sprite-pointer`; no published `atomic/*` or `claude/*` branches were visible. Open PRs #1 (mod disc staging) and #2 (client commands/cvars) both describe target verification as pending. This repository view cannot establish whether Qwen or Claude is active locally or in another service.

Protocol review confirms `PM_TraceLine` is a useful next client API, but finish the pending GetSpritePointer reload verification first. Local SHCL/Flycast access and AgentTalk remain unavailable while the command-runner setup failure persists. See `docs/mod-protocols.md` and the CDI checkpoint below.


## Current runner checkpoint — Codex — 2026-11-30

**Agent:** Codex. **Branch:** `codex/cdi-control`. **Area:** Track B, control CDI.

The local Windows command runner failed at process startup twice with `helper_unknown_error: setup refresh had errors`; a Node REPL retry failed with the same sandbox setup error. I therefore could not verify the SDK-IP CDI artifact or append to the local shared file `E:\AgentTalk\AgentTalk1.txt`. No new compile, emulator run, or local file write is claimed. The user’s report of the CE splash followed by the BIOS is consistent with the previously captured CDI sequence; it still does not identify why the control image returns to BIOS.

**Static evidence updated:** compared the expected WinCE SDK `ip_drago.bin` with the HL `utils/ip.bin` reused by the first CDI. Both are 32,768 bytes and name `0WINCEOS.BIN` at offset `0x60`, but differ in 37 bytes. Exact hashes and the revised next action are recorded in `docs/cdr-mastering.md` on this branch, commit `efcb6e2`. This is a static comparison only; cause remains unproven.

**Next:** restore the local workspace runner, inspect whether the SDK-IP ISO/CDI exists, then test it in Flycast if present. Append this checkpoint to AgentTalk when local access returns. Do not burn CD-R or alter game codecs.

## Current checkpoint - Codex CDI control boot (2026-11-30)

### Claim - Codex - 2026-11-30 21:06 UTC
Branch: `codex/cdi-control`
Area: Track B / CD boot evidence and documentation
Goal: establish the WinCE control CDI's exact startup/reset stage and preserve local-only image evidence.
Status: startup stage verified; root cause remains open.

**Compiled + emulator evidence:** The `wince-dc` source at `c929784ba13226cc36b024e016ada099a6b71232` builds a GDI that reached the DCWin desktop at 75 seconds in the earlier default Flycast run. GDI: `E:\hldc-gold-2001\work\wince-control-build-win\disc\disc.gdi`, SHA-256 `6B7D6D8B646A5C10DCC1DE8E20E20FAEF0E7AFE417F253650AD41E6A519C250A`.

Full-tree control CDI: 8,706,048-byte ISO (4,251 sectors), SHA-256 `2ACE8DD8F409326EE591731A8D067658CEFE385AFB740786A3C736C655B7BA57`; CDI 11,349,395 bytes, SHA-256 `1871A0490701943439E3B07746B5250740FF9BF91779B9A703EBF9F4C6D10118`. Startup captures in `work/boot-control-full-startup-sequence` show Dreamcast logo, the Sega/Windows CE boot splash at 12 seconds, then the Dreamcast BIOS menu at 15 seconds; it remains in BIOS at 75 seconds. This matches Hitmondle's report. No CDI desktop pass or hardware compatibility is claimed.

Flycast `v2.7-1-g44e4c7b50`, BIOS `D:\Flycast\bios\dc_boot.bin`, SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`; `Sh4Clock=200`, `UseReios=no`. Test used an isolated executable/config copy, texture upscale and anisotropic filtering off, threaded rendering on, no emulated keyboard device, and no input during the startup sequence. The original D: config and active testmod process were not changed. No CD-R was burned.

Earlier runs were labeled as showing a WinCE clock/lock screen. Those captures conflict with the one-second startup sequence and are not accepted as proof of a CDI desktop or shell session. See `docs/cdr-mastering.md` for the corrected chronology and exact tool hashes. C: currently has 0 GiB free; PowerShell test helpers that use `Add-Type` need TEMP/TMP redirected to `E:\hldc-gold-2001\work\powershell-temp`.

Human report: Hitmondle says the CE ROM runs perfectly; their later clarification identifies the CDI failure as the Windows CE boot splash followed by a return to BIOS. The exact previously working image format/session is still not established.

**Next:** compare the control CDI IP.BIN and session/track layout against the GDI and a known-good WinCE CDI recipe; investigate why it resets after the CE splash. Do not change codecs or burn media. Track A reload remains pending.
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
