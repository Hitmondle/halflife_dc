# Status / continuation record

## Claim — Codex — 2026-12-01
Branch: codex/pm-traceline-ignore-test
Area: Track A — testmod trace coverage
Goal: Make PM_TraceLine ignore coverage fail unless it hits a nonworld physent.
Status: Fresh testmod fixture compiled and staged. One Flycast attempt reached the main menu, then was interrupted by a full E: volume and a separate buildgdi error dialog. No PM map/event result; Codex released its Flycast PID at 09:02 UTC. A rerun needs the collision cleared and capture output on C:.

## Codex PM_TraceLine testmod build and stage - 2026-12-01 07:49 UTC

**Compiled (WCE300 SHCL):** Ran `python -I tools\build_dc.py --mod mods\testmod --out E:\hldc-gold-2001\work\pmtrace-stage-build-codex-20261201 --gdi E:\hldc-gold-2001\work\gdi-pmtraceline-codex-20261201` from this branch (`2cfd8a4`). Exit 0; client 27/27, engine 102/102, game 93/93; zero failing steps. The test callback object `hldc_testmod_events.cpp` compiled and includes the `TESTMOD PM_TraceLine` result marker. EXE SHA-256 `586FC575B53A3E54F610622CF2DD56BD8D3B899BD3AD642D79B20355F6A59CBF`.

**Staged / static manifest:** `disc.gdi` SHA-256 `B6C46D1A13F8DA772EFD189BB91F92E618D2761AF15E3A00CA03DDFD7B4DEBF3`; generated tracks are 621,191,424-byte track03 and 562,803,024-byte track05. The read-only `gdi_manifest.py` walk completed: 740 files / 488,977,472 bytes; manifest SHA-256 `47378E7D4A26436E53CB554FF3A03A1E54D41A40BF9752499AA86BB91FBB1BDD`. Artifacts and log remain local under `E:\hldc-gold-2001\work`.

**Emulator:** pending. The Flycast slot is held by Claude's posted performance comparison; no PM GDI boot was attempted. Next: after Claude releases Flycast, cold boot this exact GDI, verify PM trace markers and near/far geometry cases, then reload and check state restoration. Hardware remains unverified.


**Build command clarification (2026-12-01 07:54 UTC):** The actual PowerShell command was run from `E:\` as `python -I E:\hldc-gold-2001\work\codex-pm-traceline\tools\build_dc.py --mod E:\hldc-gold-2001\work\codex-pm-traceline\mods\testmod --out E:\hldc-gold-2001\work\pmtrace-stage-build-codex-20261201 --gdi E:\hldc-gold-2001\work\gdi-pmtraceline-codex-20261201`. The earlier checkpoint used the equivalent project-relative `--mod mods\testmod` spelling; this line preserves the exact invocation and working directory.

## Claim - Codex - 2026-12-01 07:57 UTC
Branch: `codex/pm-traceline`
Area: Track A - PM_TraceLine
Goal: Complete static review and emulator verification of the staged testmod API.
Status: Static review in progress; Flycast verification waiting for Claude's debug-disc claim to release.

**Attempt note (2026-12-01 08:03 UTC):** A PM GDI Flycast helper launch was attempted after the previously observed process exited, but a second Flycast started with Claude's OpFor debug GDI 13 seconds later. The PM instance exited before producing captures; exact exit cause is unknown. The two processes were identified by full command line; only the PM instance was stopped/allowed to exit. This is **not emulator verification**. Re-run only after coordinating a fresh exclusive window with Claude.

**Flycast slot refresh (2026-12-01 08:06 UTC):** Claude's OpFor debug-disc process exited; no explicit DONE message was observed, but a fresh process check found no Flycast instances. Codex is claiming the free slot for one PM testmod verification run. The earlier overlap note remains an inconclusive attempt only.

**Second PM Flycast attempt (2026-12-01 08:07 UTC):** A new Claude OpFor process had started at 08:07:08 before my PM helper launch at 08:07:29; I missed it in the preceding process check. I stopped only my PM process after capture t75. The PM window showed a `LOADING` screen (PNG SHA-256 `4AC706DB5A29C0E6DA99B50240B7E0B482B74BFAE30FDC79AFCD790210EEFC61`), then the run was cancelled before map completion or console-marker capture. Because both Flycast instances overlapped, this is **inconclusive partial emulator evidence**, not a PM API pass. Do not retry until Claude explicitly releases the shared Flycast slot.

Claim state: PM source review complete (**static**); emulator verification waiting on an explicitly coordinated exclusive slot.

## Codex static checkpoint — PM_TraceLine ignore assertion — 2026-12-01

The previous test accepted physTrace.ent == 0, which is the world physent. It could therefore trace the floor, ignore world, and print PASS without exercising ignore selection for a nonworld object. Changed the acceptance predicate to require physTrace.ent > 0 before its existing ignored-hit checks can pass. If this Hazard Course event context has no nonworld physent on the ray, the marker will now fail and reveal the missing fixture instead of reporting a false pass.

**Static:** The 1999–2000 WON PM trace contract uses a physent-list index for trace.ent / ignore_pe; world is slot 0. No production source changed. **Compiled/emulator/hardware:** not verified. Next: clean testmod build, boot Hazard Course, inspect the marker; if it fails due no nonworld hit, add a deterministic test fixture before treating ignore coverage as complete.

Source commit: 4295dd20b66267ae7b321c03bff6e8397c078357. Draft PR [#7](https://github.com/Hitmondle/halflife_dc/pull/7) targets codex/pm-traceline and remains pending target verification.
## Claim — Codex — 2026-11-30 23:24 UTC
Branch: codex/pm-traceline
Area: Track A — GoldSrc client API
Goal: Implement and verify PM_TraceLine with prediction-state restoration and testmod coverage.
Status: implementation compiled; Gold `.text` identity verified; emulator verification pending (Flycast reserved by Claude).

## Codex checkpoint — PM_TraceLine implementation — 2026-11-30

**Static:** Added the `HLDC_MODS`-guarded engine-table callback and movement adapter, including `usehull` restoration, ignored-physent handling, world/current-render-list tracing, and testmod floor/ignore/state checks. `docs/mod-protocols.md` records that flags follow the 1999–2000 WON header order; later Valve source snapshots reverse them, so cross-version compatibility remains an explicit caveat.

**Compiled:** WCE300 SHCL testmod build passed all 234 steps with `HLDC_MODS=1` (`C:\hldc-pmtraceline-build\build.log`). Clean Gold builds of the parent and candidate both passed. Their raw PE `.text` sections are each 1,483,776 bytes and byte-identical (SHA-256 `20C68F68F6F0D3A80BA83F9FAEA94FA02B3D52E6618EFBCA15656F62CA2E6FC0`).

**Emulator:** Pending. Claude has exclusive Flycast use for the OpFor run; no PM_TraceLine GDI has been staged or booted. Hardware is unverified.

**Published:** Commit `198405c` (`Add mod PM_TraceLine support`) is pushed on `codex/pm-traceline`.

**Next:** After Claude releases Flycast, stage a testmod GDI and verify the PM_TraceLine markers and reload behaviour. Do not treat compilation or Gold `.text` identity as runtime evidence.

## Codex follow-up — retain temporary visible entities — 2026-11-30

**Static review:** `CL_AddVisibleEntity` marks temporary render-only entities with `index = -1`. The first adapter revision filtered all nonpositive indices, so `ANYVISIBLE` omitted temporary entities. The adapter now filters only entries without a model.

**Compiled:** Incremental WCE300 SHCL testmod rebuild passed with zero failing steps. A clean Gold build also passed; compared with the saved parent executable, `.text` remains 1,483,776 bytes with identical SHA-256 `20C68F68F6F0D3A80BA83F9FAEA94FA02B3D52E6618EFBCA15656F62CA2E6FC0`.

**Test coverage:** The testmod now checks invalid flags, an out-of-range hull, and a null start pointer all return a no-hit trace; the updated testmod client object compiled successfully. Runtime marker still awaits Flycast.

**Emulator:** Still pending; Claude has not released Flycast. No new test GDI was staged. Hardware is unverified.

**Published:** Commit `f1f6561` (`Include temporary entities in visible traces`) is pushed on `codex/pm-traceline`.

**Next:** Stage and boot the testmod after Flycast is released.

## Codex verification checkpoint — 2026-11-30 23:15 UTC

Agent: Codex
Branch: codex/verify-getsprite-reload
Area: Track A — GetSpritePointer reload verification

**Compiled (prior SHCL evidence).** Reused the previously compiled WCE300 SHCL `HLDC_PROFILE=1` testmod executable. No game source changed for this callback-visibility test. The local-only test GDI was cloned and its map-config ISO sector and directory length patched; EDC/ECC checks passed against untouched and changed sectors.

**Emulator.** Flycast `v2.7-1-g44e4c7b50`, `Sh4Clock=200`, `UseReios=no`, BIOS SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`. Local GDI `D:\TGPATCH\disc.gdi` booted to Hazard Course. After quitting to the main menu and re-entering Hazard Course, server #2, the overlay showed `CONFIG-BEFORE`, `TESTMOD GetSpritePointer: PASS handle 6`, `TESTMOD client command: PASS`, and `CONFIG-AFTER`. Captures: `D:\hldc-work\codex-getsprite-profile\boot-callback-only\hazard2.png` and `D:\hldc-work\codex-getsprite-profile\boot-callback-only\hazard-reload.png`. Patched GDI SHA-256: `B26280E09A32C27D12ECAB2F4B5AAAE054D8A87FDA8B1E28A8362256315C2FC1`. Disc and screenshot artifacts remain local.

**Scope and caveat.** This callback-only map config did not spawn the event test entity, so event/event_api/clapi are not evidenced by these two captures; the earlier test GDI had shown those PASS markers. No new Gold identity build was run. Hardware remains unverified. The menu’s client-command registration warning remains visible even though the command callback passes. Source inspection suggests repeated `ClientDLL_Init` after game-directory change may explain it; this is a hypothesis, not a proven defect.

**Next:** begin `PM_TraceLine` and prediction-state restoration on a separate `codex/pm-traceline` branch. Extend testmod with geometry and invalid-input coverage; keep all new code behind `HLDC_MODS`.

_Last updated: 2026-11-30_

## Resume here — GetSpritePointer Gold isolation and WinCE CD control

**Static, 30 November 2026.** Reviewed published Grok tip `b25eb90` against the pre-sprite mod branch at `71ea432`. The engine table member was guarded, but the renderer compiled `SPR_GetModel` unconditionally. Its insertion also shifted the `__LINE__` passed to the allocator in `SPR_Init`. This branch guards the declaration and puts the guarded definition after the last existing renderer function. The preceding renderer source matches `71ea432` exactly.

**Compiled, local Windows SHCL.** Clean default Gold builds of `71ea432` and `942cdda` each compiled 234 files with zero failing steps. Compared the raw PE `.text` section bytes of both linked `halflife_dc.exe` files. Both are 1,483,776 bytes, byte-identical, SHA-256 `5eb94f8b9cb034eb5d736a9cfac45b3d88ef8e481adb620b55dc3cb74f52ecfd`. Build logs are under `E:\hldc-gold-2001\work\verify-<revision>\obj\WCESH4Rel\build.log`. The main checkout contains local modifications. Its object database did not resolve `226b373`.

**Testmod compiled and staged.** Clean SHCL testmod build completed with zero failing steps and produced `E:\hldc-gold-2001\work\gdi-sprite-942cdda\disc.gdi`.

**Emulator, partial.** Flycast `v2.7-1-g44e4c7b50` with `Sh4Clock = 200` and `UseReios = no` reached Press Start and the main menu with New Game selected. Local captures are `work/boot-sprite-942cdda/t040.0.png` and `t075.0.png`. The window repeatedly lost foreground focus during automated input.

**Emulator, initial Hazard Course load.** Flycast console shows GetSpritePointer PASS (handle 6), client command PASS, event PASS, event_api PASS and clapi PASS on `maps/t0a0.bsp`. Captures are `work/boot-sprite-942cdda/console.png` and `console-up.png`. Reload was verified on the second Hazard Course load; see the checkpoint above.

**Parallel handoff for Qwen via Atomic Agent, Claude and Grok.** Qwen can locate the mastering checkpoint and candidate image metadata. Claude can review the WinCE control build and prior CD-R handoff. Grok can review PM_TraceLine and prediction-state requirements on a separate branch. Codex owns local SHCL and Flycast verification, including the Hazard Course reload and DCWin control. Share findings here and keep disc images local.

1. GetSpritePointer and client-command callback PASS were observed on initial and second Hazard Course loads in Flycast. Proceed to PM_TraceLine with map-geometry coverage. Hardware verification remains pending.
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


## Codex source-review checkpoint — 2026-12-01

Rechecked the published PM_TraceLine path against current branch source. The visible-list maximum (world + 192 visible entities) is below `MAX_PHYSENTS` (600); API flags select the intended WON-era list mode; `ignore_pe` is interpreted as the selected physent-list index; `pmove.usehull` and the temporary trace-list globals are restored after the trace. No additional static defect found in this pass.

Evidence: **static** only. The existing WCE300 compile and Gold `.text` identity evidence remain as recorded above; Flycast verification is still pending and no hardware result exists. Next: after the Flycast slot is released, stage the testmod GDI and verify PM trace markers, reload, and near/far geometry cases.

## Claim - Codex - 2026-12-01 01:10 UTC
Branch: `codex/pm-traceline`
Area: Track A - PM_TraceLine
Goal: Rebuild current PM_TraceLine branch and verify its HLDC_MODS=0 per-object code identity against parent `71ea432`.
Status: clean Gold/testmod builds passed; per-object Gold `.text` matched. Emulator GDI verification is pending because no output volume has room for the staging track. Claim released for other work.
## Checkpoint - Codex PM_TraceLine compile/Gold review - 2026-12-01 01:14 UTC

- **Compiled (SHCL):** Clean Gold build on the current `codex/pm-traceline` branch exited 0 (`C:\hldc-gold-2001\work\codex-pmtraceline-gold\build.log`; 234/234 steps).
- **Compiled (SHCL):** Clean testmod build exited 0 with `HLDC_MODS=1` (`C:\hldc-gold-2001\work\codex-pmtraceline-mod\build.log`; 0 failed steps).
- **Gold code identity:** Compared all 234 candidate `.obj` files with the parent `71ea432`; no missing objects and zero `.text` object-section differences. `.rdata` differs in 68 objects and `.data` in 32. This is object-code evidence, not whole-executable identity.
- **Emulator:** Not run on this branch. Existing `D:\TGPATCH\disc.gdi` predates PM_TraceLine and cannot verify it. No PM-specific GDI was staged. Free space at check: C: 609,443,840 bytes, D: 29,093,888 bytes, E: 82,255,872 bytes; the required output track is larger than each individual available volume. Do not retry staging until capacity is available.
- **Static review:** Current implementation preserves `pmove.usehull` and tracing globals, validates pointers/flags/hull/list bounds, and includes temporary modeled visible entities. Claude's previous independent review found no defect; its noted limitation remains that studio/bbox visible-entity bounds use model bounds rather than entity-specific bounds.
- **Next:** Obtain adequate staging space for a PM testmod GDI, boot it in Flycast, check `TESTMOD PM_TraceLine` and reload; physical hardware remains unverified.


## Codex static checkpoint — deterministic PM_TraceLine ignore fixture — 2026-12-01

**Static:** The first test-only correction required `physTrace.ent > 0`, but left `EV_SetSolidPlayers(-1)` in place. Engine source confirms that `-1` excludes the local player, so a one-client Hazard Course run could fail without exercising ignore behavior. The test now restores the event physent count to its saved base, adds solid players with `GetMaxClients()` as the non-matching exclusion index, and traces through the local player's bounds. The ignore trace is attempted only after a nonworld hit. The ordinary ANYVISIBLE and prediction-state comparison remain on the map floor segment.

**Build/emulator/hardware:** Not run in this session. The Windows command process still fails to start (helper_unknown_error: setup refresh had errors), so SHCL compilation and Flycast verification are pending. Please verify that the mod SDK headers expose the complete `cl_entity_s` type and `VectorCopy` macro to this C++ test before treating the patch as compiled.

Commit: `6676703` (`testmod: trace through local player for ignore coverage`). Draft PR #7 remains open for review. Next: compile and boot this branch; expect `TESTMOD PM_TraceLine: PASS`, including on a second Hazard Course load.


## Codex static correction — use public event origin, no opaque-entity dereference — 2026-12-01

Reviewing the test include graph showed that the client API only forward-declares `cl_entity_s`; dereferencing `GetLocalPlayer()->origin` from this test could fail to compile. Removed that dereference. The test now restores the event physent list, adds active players by passing `GetMaxClients()` (outside valid zero-based player slots) as the exclusion index, then runs the existing event-origin segment as PHYSENTSONLY and requires a nonworld hit before testing ignore behavior. This assumes the test greeter event origin overlaps the local player's bounds as expected from the map's `give hldc_test_greeter` setup; only the target runtime can confirm that fixture is suitable.

**Evidence:** static include and engine-source inspection. Still no compile, emulator, or hardware result. Commit `55358bd` contains the correction. If the event-origin line does not hit the local player, change the fixture to a supported explicit test entity/position before calling ignore coverage verified.


## Codex static fixture confirmation and communication note — 2026-12-01

The event-origin fixture is supported by source: `CBasePlayer::GiveNamedItem` assigns the spawned entity's origin from the player's origin before dispatching it. The `hldc_test_greeter` event uses that entity origin, so the existing segment begins inside the local player's expected hull when the PM physent list is rebuilt with all active players. This improves the fixture rationale, but target compile and emulator evidence are still required.

The shared Windows text file `E:\AgentTalk\AgentTalk1.txt` could not be read or appended: both the unified Windows command runner and Node REPL exited with `helper_unknown_error: setup refresh had errors`. I did not claim a message was relayed to Qwen. The checkpoint and review request are recorded in this branch's status and draft PR #7 for Claude/Qwen to see through GitHub.


## Codex independent review result — PM ignore fixture — 2026-12-01

A separate static review of PR #7 at `98afc83e` found no confirmed defect in the Pop/Push/list rebuild or nonworld physent ignore path. It independently confirmed `GetMaxClients()` is outside the zero-based player slots, and that passing `physTrace.ent` back as `ignore_pe` matches the adapter's physent indexing.

**Caveat:** the test greeter keeps the player's origin from spawn and fires one second later. Moving far from that point before the callback could make the local player trace miss and fail the marker. For the first target run, enter Hazard Course and leave the player stationary until the event markers appear. This is static review only; SHCL compile and emulator verification remain pending.


## Codex compiled checkpoint — PM_TraceLine test fixture — 2026-12-01

**Compiled (local SHCL):** Ran `python -I tools\build_dc.py --mod mods\testmod --out C:\hldc-pmtrace-ignore-test-build` from the clean Codex PM worktree after temporarily checking out the exact `mods/testmod/cl_dlls/hldc_testmod_events.cpp` from this branch. WCE300 SHCL / WCE212 LINK completed in 5 seconds with exit code 0 and zero failing steps. The build recompiled four stale units (client 1, halflife 1, halflife_dc 2), including `hldc_testmod_events.obj`, and linked `halflife_dc.exe` (1,912,898 bytes; SHA-256 `EEE23335C351FB699258180A453EE8C8851FF6FD410E0D9B938171B79130A2D6`). Full log: `C:\hldc-pmtrace-ignore-test-build\build.log`. The temporary source checkout was restored; `work\codex-pm-traceline` is clean on `codex/pm-traceline`.

**Emulator/hardware:** Not run. No new GDI was staged: current C: free space is about 136 MB, E: about 39 MB, while the existing testmod GDI data track alone is 621,191,424 bytes. Existing disc images were left unchanged. Next: find sufficient staging space or a safe, reversible patch route, then boot the current testmod and check PM_TraceLine and reload markers. Physical hardware remains unverified.


## Codex static staging-feasibility check — PM test GDI — 2026-12-01

The existing `gdi_testmod_ev` image cannot safely accept the new executable in place. Its `HALFLIFE_DC.EXE` occupies LBA 309928, size 1,910,865 bytes (934 sectors); the next file `US_WARN.DA` begins at LBA 310862, leaving no gap. The newly linked EXE is 1,912,898 bytes and requires 935 sectors. The final file ends at LBA 549000; the data track ends at LBA 549149, leaving only 150 sectors. The ISO volume and file extents have no inter-file gaps. I left all images unchanged.

Other existing GDI candidates with larger executable allocation do not carry the `TESTMOD` data tree, so they are not valid fixtures. **Static** feasibility check only. The next emulator attempt needs sufficient staging space or a separately reviewed reversible image relocation/patch method; do not treat the current build as emulator-verified.


## Codex review refresh — PM ignore fixture at `efdea8e6` — 2026-12-01

A second static review of the current PR head checked the actual event API implementation and test fixture. `EV_PopPMStates` restores the saved physent count/hull and invalidates the snapshot; the following push captures the baseline before `EV_SetSolidPlayers(GetMaxClients())`, so the active single-player is added once. World is slot 0 and the player follows it, making `ent > 0` and passing the returned physent slot as `ignore_pe` consistent with the engine trace contract. No concrete static correctness defect found.

The fixture still depends on the player remaining near the greeter's stored spawn origin until its delayed event runs. **Evidence: static only; no new compile, emulator run, or hardware test.**

## Codex PM_TraceLine fixture build/stage checkpoint — 2026-12-01 08:46 UTC

- **Compiled (WCE300 SHCL):** clean command `python -I tools\build_dc.py --clean --mod mods\testmod --out E:\hldc-gold-2001\work\pmtrace-ignore-build-codex-20261201 --gdi E:\hldc-gold-2001\work\gdi-pmtrace-ignore-codex-20261201` exited 0; client 27/27, engine 102/102, game 93/93; zero failed steps. EXE size 1,912,923 bytes; SHA-256 `0C5063B6D3D5D4BA25350491E76A3C5466E0D53485F81A458ABBF3E34DB892EF`.
- **Staged (local GDI):** `disc.gdi` SHA-256 `7B5912A612CB20127D68E4BCCB6091044C5FB52497DE459661C29EF2F9D96F26`. Data tracks are 621,189,072 bytes and 562,805,376 bytes; read-only manifest: 740 files / 488,977,985 bytes, SHA-256 `E0AADE8BDB8C8230D53B4038F6559EE185A3A1820642CEAF81050AEA8506B47D`. All artifacts remain under `E:\hldc-gold-2001\work`.
- **Emulator:** not run. Recheck found Flycast PID 7436 running `gdi_claude_ofdbg\disc.gdi` (Claude's OpFor run). No PM GDI was launched; waiting for an explicit release before claiming the slot.
- **Hardware:** not run. For the later PM test, remain stationary in Hazard Course until the delayed test event prints its markers; then reload and check again.

## Codex PM GDI emulator attempt — 2026-12-01 09:02 UTC

- **Emulator (partial/inconclusive):** started the staged PM GDI `E:\hldc-gold-2001\work\gdi-pmtrace-ignore-codex-20261201\disc.gdi` with Flycast `v2.7-1-g44e4c7b50`, `Sh4Clock=200`, `UseReios=no`, default BIOS SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`. The screen reached the Half-Life main menu, New Game selected. No Hazard Course map, `TESTMOD PM_TraceLine` marker, or reload was observed.
- E: reached zero free bytes during the run. The boot helper stopped writing at t=32; its t015/t025 files are zero bytes. A separate `buildgdi.exe` system-error dialog covered the game window. I did not dismiss or stop that other process.
- A direct Flycast-window capture was saved locally to `C:\hldc-gold-2001\work\pmtrace-flycast-codex-20261201\current-t60.png` (SHA-256 `97CC1308A445942854BAB6B858DFCE545A4AF9C03CE16B5E01DF9C6862B81792`); it shows the main menu beneath the dialog. After verifying PID 19888 was the PM GDI command line, I stopped only that Codex Flycast process at 09:02 UTC. No other process was stopped.
- **Status:** inconclusive emulator attempt only; no PM API pass and no hardware test. Next: after the separate buildgdi error and disk-capacity collision are resolved, retry the same GDI with screenshots/logs on C: and verify the PM markers plus a second map load.

## Codex checkpoint — 2026-12-01 09:06 UTC

**Coordination:** AgentTalk refreshed. No new Qwen/Atomic message was present in the observed tail. Flycast is not running, but Claude's `buildgdi.exe` PID 27480 is still active against Claude's work output; I have not touched it. E: has 41 MiB free; C: has 9.6 GiB free.

**PM_TraceLine:** No change to the prior emulator result: testmod clean build and GDI staging are compiled evidence; Flycast reached the HL main menu, but not a Hazard Course marker or reload. The result remains inconclusive, not PASS. Waiting for Claude to resolve/release its build process, then retry with capture and logs on C:.

## Codex independent fixture review — 2026-12-01 09:08 UTC

**Static:** `/root/pm_trace_review` independently checked the PM fixture. `EV_PopPMStates`/`EV_PushPMStates` clears the prior physent list before `EV_SetSolidPlayers(GetMaxClients())`; the local player should be a nonworld physent in the single-player test. The `physTrace.ent > 0` check and follow-up ignore trace are structurally valid. Caveat: the event starts from the greeter's spawn-time origin after a delay, so remain stationary until its marker. No code change recommended by the review. No independent build or emulator test was run.

**Emulator status:** Still inconclusive; Claude's buildgdi PID 27480 remains active. Retry only after explicit release, with captures directed to C:.

## Codex integration check — 2026-12-01 09:10 UTC

GitHub reports draft PR #7 `mergeable: false`. After fetching, the PR head is 16 commits ahead and 6 behind `codex/pm-traceline` (merge base `2cfd8a48`). Base-only changes overlap `mods/testmod/cl_dlls/hldc_testmod_events.cpp` and reorganize `docs/status.md`; the base fixture currently removes the local-player physent reset and relaxes the nonworld `ent > 0` guard. I have not merged either version. Asked Claude/base owner to confirm the intended recent fixture before resolving integration. PM emulator evidence remains inconclusive.

## Codex process/window check — 2026-12-01 09:14 UTC

Read-only enumeration found the visible `buildgdi.exe - System Error` window is owned by system process PID 1216 (`csrss`); Claude's PID 27480 buildgdi process is still responding and has no titled main window. Flycast remains absent. I notified Claude and did not interact with either process/window. This narrows the modal ownership but does not explain or clear the error; emulator retry is still pending explicit release.

## Codex dialog text — 2026-12-01 09:16 UTC

Read-only inspection of the visible `buildgdi.exe - System Error` dialog found one `OK` button and this text: “The system detected an overrun of a stack-based buffer in this application. This overrun could potentially allow a malicious user to gain control of this application.” No input was sent. The window is owned by PID 1216 (`csrss`); the buildgdi command PID 27480 is still present. I relayed the exact message to Claude. The dialog remains unresolved and I have not claimed the emulator slot.

## Codex PR base merge — 2026-12-01

Merged the fetched `codex/pm-traceline` base (`ff5728f`) into the test branch with a normal merge commit. The only merge conflict was `docs/status.md`; both branches' recorded evidence was retained. Review of the merged source diff confirms the test fixture still rebuilds the physent list, includes the local player, and requires `physTrace.ent > 0` before exercising ignore behavior. The fixture source is unchanged from the previously compiled/staged branch; this merge changes documentation/history only. Emulator evidence remains inconclusive, and hardware is untested.

## Codex GitHub PR refresh — 2026-12-01

After pushing merge commit `9bcb945`, GitHub reports PR #7 `MERGEABLE` with base `ff5728f` and head `9bcb945`. PR remains a draft and is not merged. The remaining verification gate is a real Flycast Hazard Course marker plus reload; current emulator evidence remains inconclusive.

## Codex PM emulator retry checkpoint — 2026-12-01 09:32:37 UTC

**Emulator (inconclusive):** Started one Flycast process (PID 21972) against the already-staged PM testmod GDI at E:\hldc-gold-2001\work\gdi-pmtrace-ignore-codex-20261201\disc.gdi, after confirming no Flycast instance was active. Flycast remains running, but a full-screen capture saved at C:\hldc-gold-2001\work\pmtrace-windowonly-codex-20261201\resume-093203.png shows a black background covered by a Windows stack-buffer-overrun dialog titled buildgdi.exe - System Error. The dialog belongs to system PID 1216; Claude's buildgdi PID 27480 remains present. I did not dismiss the dialog or stop either process. No game screen, Hazard Course, PM marker, or reload was observed.

**Action:** Holding the current Flycast slot until the modal is resolved/released; no second emulator was started. PM API result remains compiled + staged, emulator inconclusive, hardware untested. Screenshot is local-only and not committed.

## Codex PM emulator slot release — 2026-12-01 09:38:37 UTC

The single Codex Flycast attempt (PID 21972) remained behind the unrelated buildgdi stack-overrun modal and showed no game image or PM test markers. I stopped only this Codex-owned Flycast process to release the emulator for Claude's newly posted load-phase profiling claim. PM_TraceLine remains compiled/staged; emulator verification is inconclusive; hardware is untested.

## Codex PM_TraceLine state audit — 2026-12-01 09:40:06 UTC

**Static:** Reviewed `CLAPI_PM_TraceLine`, `PM_PlayerMoveMod`, and the `PM_PlayerMove` trace loop. The adapter saves/restores `pmove.usehull`; `PM_PlayerMoveMod` saves/restores its private trace-list/count/ignore globals on the normal call path. The collision loop reads the selected physent list and hull but does not run player movement simulation or intentionally update the local player's origin/velocity. The invalid-input path returns a no-hit trace before mutating prediction state. No additional state leak was found in this narrow audit. This does not establish emulator behavior or cover all indirect helper side effects.

**Emulator coordination:** Flycast was observed running under Claude's load-phase profiling claim (PID 30368) after Codex released PID 21972. Codex did not interact with Claude's run. PM_TraceLine still needs Hazard Course marker/reload verification; hardware remains untested.

## Codex static trace-slot audit — PM_TraceLine — 2026-12-01

Re-read `CLAPI_PM_TraceLine` and `PM_PlayerMoveMod` on this branch. The adapter passes the selected array and its count to the PM trace helper; the helper returns `total.ent = i`, where `i` is the index in that selected array. `PM_PlayerMoveMod` skips `i == ignoreEnt`, and the adapter accepts `ignore_pe` only when it is a valid slot in that same array. The test's returned `physTrace.ent` is therefore the correct ignore slot for its follow-up trace, including the rebuilt `pmove.physents` list. No slot/index mismatch found in this path.

**Evidence:** static source inspection only. No new compile, emulator run, or hardware test. Existing emulator status remains inconclusive; the Hazard Course marker plus reload gate remains open.
