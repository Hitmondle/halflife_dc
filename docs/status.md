# Status / continuation record

## Codex checkpoint — WinCE CDI control cold boot — 2026-12-01

**Agent:** Codex. **Branch:** `codex/cd-control-boot-audit`.

**Emulator evidence (negative for this CDI, not a DCWin runtime verdict):** Cold-launched the local `wince-full.cdi` in `D:\Flycast\flycast.exe` using the default BIOS (`dc_boot.bin`, SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`). Flycast config was `Sh4Clock=200`, `UseReios=no`, `maple_sdl_keyboard=1`. At 20 and 75 seconds the display was black; at 95 and 120 seconds the Dreamcast system menu was visible. A host `X` key press at 80 seconds did not visibly launch Play. The run did **not** show the DCWin desktop or Windows CE application. CDI SHA-256 `1871A0490701943439E3B07746B5250740FF9BF91779B9A703EBF9F4C6D10118` (11,349,395 bytes). Flycast executable SHA-256 `F41C1A4243274CAF9A183114BD610407835521A011A48B18326E5E957E6F4E6B`; version metadata was not exposed in its file properties.

Captures are local at `E:\hldc-gold-2001\work\boot-wince-cdi-codex-20261201\` (`t020.0.png`, `t075.0.png`, `t095.0.png`, `t120.0.png`). Their SHA-256 values are recorded in AgentTalk. The black frames and system-menu frames are visually distinct. This does not resolve whether a separately observed “Powered by Windows CE” splash represents a booting control: splash/BIOS/menu is not evidence that the DCWin loader reached its desktop. The already-established DCWin GDI desktop boot remains separate evidence and does not prove CDI boot.

**Next:** Repeat with an unambiguous Dreamcast controller A input (the keyboard X event did not change the menu), and capture the CDI boot menu/loader transition. Then compare a known-working CDI control with the Half-Life CD candidate before touching disc contents. No source, prototype or disc-mastering files were changed here. Hardware remains unverified.

**Evidence record:** `emulator` for the observed CDI path only; no compile or hardware evidence in this checkpoint.

**Follow-up — alternate control CDI and input correction:** Also cold-launched `cdi-control\wince.cdi` (4,233,909 bytes; SHA-256 `996EEE0E483A4125D15A841C5430BCBC8551F95BD3229F293ACE90EFB36CBDF1`) with the same Flycast/BIOS settings. It was already at the Dreamcast system menu by 75 seconds and remained there at 105 and 125 seconds. Captures: `E:\hldc-gold-2001\work\boot-wince-cdi-small-codex-20261201\`. The X key event in the first run was a Dreamcast-keyboard event (`maple_sdl_keyboard=1`), **not** a controller-A event; it occurred before the menu appeared, so no controller action was tested. Flycast version string embedded in the executable is `v2.7-1-g44e4c7b50`; executable SHA-256 is `F41C1A4243274CAF9A183114BD610407835521A011A48B18326E5E957E6F4E6B`.

**Static:** The generated full CDI ISO System Area exactly matches its staged 32 KiB `IP.BIN`, whose bootfile field is `0WINCEOS.BIN`. The upstream [WinCE disc script](https://github.com/maximqaxd/wince-dc/blob/master/toolchain/make-disc.ps1) describes that CDI route as bootable, but both locally generated CDI variants returned to the BIOS system menu here. The separately tested DCWin GDI desktop remains distinct. Cause is unresolved; this evidence narrows the issue to the CDI boot path or emulator/input presentation, not the WinCE image alone.

**Next:** Inspect/compare CDI session and track layout against a verified working self-boot CDI, and test the BIOS Play action using a real mapped controller if needed. Do not treat the host keyboard X event as a controller test or burn a CD-R based on the GDI result.

**Static follow-up — boot-sector delta:** Reconstructed the first 32 KiB of IP.BIN from the desktop-booting control GDI's raw track 03 (Mode 1 user data) and compared it with the CDI's staged HL `utils/ip.bin`. The first 256 bytes match, including the `0WINCEOS.BIN` bootfile field. Exactly four bytes differ at offsets `0x108–0x10B`; reconstructed GDI IP.BIN SHA-256 is `dcb46b1e9ba1680b9308dc714763f888afe5a208c9154699be5493de7e8fe01b`, staged CDI IP.BIN SHA-256 is `586f3f8916cc7cb191b80d8031bbb364127cde72e32b4ec4e86e328c7768adaf`. The GDI descriptor uses track 03 at LBA 45000 and track 04 at LBA 544926; the CDI recipe uses session offset 11702. This is a concrete candidate delta, but the four bytes' meaning is not identified and it is **not** yet a root-cause finding.

**Source confirmation:** The local `wince-control-src\utils\ip.bin` has the same SHA-256 as the original full CDI IP.BIN (`586f…8adaf`); the reconstructed GDI track image differs from this source at exactly those four offsets. This delta is introduced in the GDI output path (likely by `buildgdi`), but its semantics remain unknown. Substituting it into both Audio/Data and Data/Data CDIs did not alter the boot result.

**Controlled experiment — GDI IP.BIN substitution (image generation + emulator):** Replaced only the first 32 KiB of the existing full-control ISO with the IP.BIN reconstructed from the DCWin desktop-booting GDI. Every byte after offset 32767 was verified unchanged. Input ISO SHA-256 `2ace8dd8f409326ee591731a8d067658cefe385afb740786a3c736c655b7ba57`; patched ISO SHA-256 `0f3631a171c61636cdc11ff85d87f20176b6fc9913ab796b929dacecefef56f2`. Converted using local IMG4DC `cdi4dc` 0.3b (SHA-256 `D8FBC76D7B9765B709AB262F6654F9488F2C3A956D0A5FC953A30FAB70CBF41F`); output CDI is 11,349,344 bytes, SHA-256 `B87928123EB08EFE85921EBC2A2108CFD51FEC1699F51759F36EF2254F71610F`. Flycast `v2.7-1-g44e4c7b50`, isolated reference profile, same BIOS, `Sh4Clock=200`, Reios off, enhancements off, Maple keyboard disabled, no input: t=12 showed the Sega/Windows CE splash; t=15, 30 and 75 showed the Dreamcast BIOS menu. Thus the four-byte difference by itself does **not** explain the return to BIOS. Captures/hashes are in AgentTalk and local `E:\hldc-gold-2001\work\boot-wince-cdi-gdi-ip-codex-20261201\`.

**Correction:** The full CDI tested first used the HL `utils/ip.bin` (hash `586f…8adaf`), not SDK `ip_drago.bin`; the latter was tested separately in `cdi-control-sdk-ip` and also returned to BIOS, as documented on `codex/cdi-control`. Local tools were found at `E:\hldc-gold-2001\work\img4dc\cdi4dc\cdi4dc.exe` and `E:\hldc-gold-2001\work\xorriso-win\xorriso-exe-for-windows-master\xorriso.exe`. Debian WSL still reports I/O errors, but it did not block this Windows-side experiment.

**Next:** Compare how the CDI converter represents the session and IP/boot tracks against an independently verified self-boot CDI. The IP.BIN substitution did not change the failure stage; the cause remains unresolved. Do not burn CD-R or alter Half-Life data. Hardware remains unverified.

**Controlled Data/Data follow-up — GDI IP.BIN substitution (image generation + emulator):** Started from the prior no-session-offset Data/Data ISO (`wince-datadata.iso`, 8,718,336 bytes, SHA-256 `7c8d2d2f08ec9345adc1402c0595217729ae78474bca635a3330fa04fdd0e8cc`; its original IP.BIN was SDK `ip_drago.bin`, SHA-256 `95f18d105e3145b24a417fad6f5bb036b811908f708c05b41b06b5713822f1cb`). Replaced only its first 32 KiB with the same GDI-reconstructed IP.BIN and verified the remaining ISO bytes were unchanged. Patched ISO SHA-256 `ce678d9ec274408d6209da1a4e827842c3df4e488f0fab61423ab4b7d9ad1d7f`; IMG4DC `cdi4dc -d` completed successfully; output CDI is 11,356,173 bytes, SHA-256 `5583674cc112dc748da2afec0aa02042cfb13c835a75903dab6234ae7efe595d`.

Flycast `v2.7-1-g44e4c7b50`, isolated reference profile/BIOS, `Sh4Clock=200`, Reios off, enhancements off, Maple keyboard disabled, no input: t=12 showed the Sega/Windows CE splash; t=15, 30 and 75 showed the Dreamcast BIOS menu. Captures/hashes are in AgentTalk and `E:\hldc-gold-2001\work\boot-wince-cdi-datadata-gdi-ip-codex-20261201\`. The GDI-reconstructed IP.BIN also failed in Data/Data. Combined with the Audio/Data result above and earlier SDK-IP/Data/Data run on `codex/cdi-control`, neither this IP.BIN choice nor the tested Data/Data format explains the return by itself. The common post-splash WinCE boot path or CDI-specific loading remains under investigation; this is a narrowed hypothesis, not a proven cause.

**Next:** Compare the CDI session/boot-track presentation with a known-good self-booting CDI, ideally using the exact same Flycast profile and BIOS. Keep generated images local; no CD-R burn or hardware result is authorized by these emulator checks.

**Independent positive CDI control — emulator + static track inspection:** Cold-booted an existing local Dreamcast indie CDI read-only in Flycast `v2.7-1-g44e4c7b50`, the same isolated profile and BIOS used for the WinCE runs (BIOS SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`; `Sh4Clock=200`, Reios off, enhancements off, Maple keyboard disabled, no input). Image size 3,079,750 bytes, SHA-256 `DDE185F3F2B060869239F860F1D6E315080331C5D5A950B52CB82CA61120AB96`. It showed its boot logos at 12 and 15 seconds, its game menu by 30 seconds, and remained at that menu at 75 seconds. This is a positive control for Flycast CDI boot in this setup; no hardware result.

The existing local CDI parser reports the same Audio/Data TOC shape as the WinCE CDI: session 0 audio track, 2352-byte sectors, LBA 0, 150-sector pregap, 302 sectors; session 1 data track, mode 2 / 2336-byte sectors, LBA 11702, 150-sector pregap. The independent game data track is 713 sectors; the WinCE full control is 4253 sectors. The successful disc IP.BIN boot-file field is `1ST_READ.BIN`; WinCE uses `0WINCEOS.BIN`. The common track/session skeleton matching and positive boot weaken the general “Flycast cannot boot CDI” hypothesis. The failure is now specific to the WinCE boot-file/image path or a WinCE-specific assumption in that path; the exact cause remains unproven. The parser's reconstructed copy and all screenshots remain local under `C:\hldc-gold-2001\work\inspect-frog-feast-cdi\` and `E:\hldc-gold-2001\work\boot-independent-cdi-frog-feast-20261201\`; the source disc was not copied into Git or modified.

**ISO9660 extent comparison (static):** The reconstructed view places both primary volume descriptors at absolute LBA 11718. The positive CDI root is at LBA 11730 (4096 bytes) and its `1ST_READ.BIN` extent begins at LBA 11734 (173,868 bytes). The WinCE CDI root is at LBA 11721 (2048 bytes) and `0WINCEOS.BIN` begins at LBA 11729 (2,105,344 bytes). Both records lie inside their respective data-track ranges; the local parser reports no out-of-range extent. This rules out a simple “file points beyond the track” explanation in these reconstructed views, but it does not prove the WinCE IP.BIN uses the same extent interpretation.

**Next:** Trace the WinCE IP.BIN/file-load path against the confirmed ISO9660 extent and session-LBA values, then design one minimal WinCE boot test that preserves the working Audio/Data track layout. Do not burn CD-R or change Half-Life assets.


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


## Codex checkpoint — WinCE control build-path review — 2026-12-01

**Claim — Codex — Track B (CD boot isolation):** reviewed the current public `maximqaxd/wince-dc` build scripts against the local CDI/GDI observations. Claim released after this static comparison.

**Static evidence:** The upstream [README](https://github.com/maximqaxd/wince-dc/blob/master/README.md) presents `gdi` as the standard full-chain target and describes `make-disc.ps1` as an alternative CDI route. The [GDI script](https://github.com/maximqaxd/wince-dc/blob/master/toolchain/make-gdi.ps1) uses HL-DC `utils/ip.bin` and `buildgdi.exe` to produce the ISO metadata track and a separate high-density file track. The [CDI script](https://github.com/maximqaxd/wince-dc/blob/master/toolchain/make-disc.ps1) instead uses `ip_drago.bin`, `mkisofs -C 0,11702 -G ...` and `cdi4dc`; its comment says the BIOS reads `0WINCEOS.BIN` from the ISO9660 root. The [real-layout script](https://github.com/maximqaxd/wince-dc/blob/master/toolchain/make-gdi-real.ps1) explicitly clones a real game GDI for strict GDEMU layout, but this statement is about that GDI/GDEMU route and cannot by itself explain CDI behaviour.

**Interpretation:** This independently supports keeping the working control GDI and failing CDI as separate boot-path evidence. The source comments label the CDI output “bootable,” but they are not a recorded CDI emulator/hardware test. No root cause is established. Human reports DCWin boots; the report did not specify image format in this message. Existing recorded evidence is GDI reaching the desktop, while the tested CDI reaches a Windows CE splash and then the BIOS/system menu; a splash alone is not desktop/application success.

**Next test:** When local execution is available, cold-boot the exact CDI with an explicitly mapped controller and capture the transition after the CE splash. If it returns to BIOS, make one diagnostic CDI from the identical built `0winceos.bin` using the already-working GDI IP.BIN and compare. Preserve the same data ISO/tree and document hashes; avoid further game-data changes or physical burns. Static only; no local build/emulator run in this checkpoint. Hardware unverified.


## Codex follow-up — interpret the Windows CE splash — 2026-12-01

**Static/inference:** The Dreamcast boot references agree that IP.BIN contains the license/MR display and names the executable, but the ordering matters: Marcus Comstedt's [2000 boot-flow description](https://mirror.tcb13.com/mc.pp.se/dc/ip.bin.html) says the boot ROM loads both IP.BIN and the named executable before transferring control to the license-screen code. The WinCE control's [CDI script](https://github.com/maximqaxd/wince-dc/blob/master/toolchain/make-disc.ps1) names `0WINCEOS.BIN`. Therefore the CE-branded splash is compatible with IP.BIN running after the boot file was read/loaded; it does not prove that the WinCE image executed successfully or that DCWin reached its loader UI/desktop. Return to BIOS occurs later in the chain, but the exact failing stage is not instrumented. No new local emulator test was run.

**Next diagnostic:** On the exact CDI, verify IP.BIN's field at offset `0x60`, then compare the referenced root-directory record and file extent/length against the ISO view and data-track address space. Capture the point where it returns to BIOS. The earlier parser found both extents within the reconstructed track bounds, so this needs checking against Dreamcast loader interpretation rather than another generic out-of-range check. No game assets changed; hardware unverified.


## Codex evidence reconciliation — DCWin Loader versus CDI — 2026-12-01

**Recorded emulator evidence (from the separate published mastering log; not rerun in this checkpoint):** The control GDI `6B7D6D8B646A5C10DCC1DE8E20E20FAEF0E7AFE417F253650AD41E6A519C250A` reached the DCWin Loader in the isolated reference Flycast profile; after Enter, it reached the desktop. The same log records both control CDI variants returning to BIOS after the CE-branded IP.BIN display. See [the detailed local mastering log on `codex/cdi-control`](https://github.com/Hitmondle/halflife_dc/blob/codex/cdi-control/docs/cdr-mastering.md). Thus “DCWin loader boots” is supported for the GDI, while the authored CDI boot remains unverified/negative in the recorded emulator tests.

**Static context:** That log also records that the vendored SDK `makecd.bat` only stages `0winceos.bin` and OS modules; adjacent GD Workshop instructions describe GD-ROM assembly, not the tested `mkisofs + cdi4dc` CD-R recipe. The current CDI failure therefore cannot yet be attributed to an invalid Half-Life CD layout; first establish a known-good WinCE CDI path or reproduce the exact format/image from the successful report.

**Evidence level:** historical emulator evidence accurately transcribed from project log; static source context. No new build, emulator run, or hardware test. Physical hardware remains unverified.


## Codex static lead — self-boot IP.BIN patch step — 2026-12-01

**Static lead (hypothesis, not root cause):** The [Echelon 2000 self-boot procedure](https://github.com/esc0rtd3w/dreamcast-tools/blob/master/selfboot/selfboot-toolkit/Tutorial/Echelon%20Selfboot%20Tutorial.txt) distinguishes WinCE from Katana boot files: BINHACK leaves `0WINCEOS.BIN` unchanged but still “hacks” the IP.BIN for self-boot purposes. Later, IPINS inserts the resulting IP.BIN into the generated ISO. The current WinCE `make-disc.ps1` uses `mkisofs -C 0,11702 -G IP.BIN` and `cdi4dc`, without a documented BINHACK step. The `-G` option already copies up to 32,768 bytes into the ISO's first bytes/system area ([xorrisofs manual](https://manpages.debian.org/wheezy/xorriso/xorrisofs.1.en.html)), covering the insertion role described for IPINS; this does not establish that it performs BINHACK's in-place self-boot patch. A missing IP.BIN patch for MIL-CD session boot is therefore a concrete differential to test, not a proven cause. The historic tutorial is not a WinCE SDK validation, and other CDI boot failures remain possible.

**Next controlled test (when local execution is available):** Preserve the built WinCE image and current CDI. Copy the control files to a fresh scratch directory; run BINHACK (or an independently validated equivalent) on copies of the SDK IP.BIN and WinCE boot image using the exact session offset, inspect the exact changed bytes and hashes, and confirm the tool leaves `0WINCEOS.BIN` unchanged. Rebuild the ISO with `-G` to insert the patched IP.BIN, reconvert with the same cdi4dc, and boot with the same Flycast/BIOS/profile. Compare against the unpatched CDI. Do not patch any Half-Life or prototype image and do not burn media. No new build/emulator/hardware test was performed for this lead.


## Correction — IP.BIN screen ordering — 2026-12-01

My prior note that the CE-branded splash proved only the IP.BIN stage was too strong. The 2000 Dreamcast Programming reference states the BIOS loads the named boot executable before it transfers control to the IP.BIN license-screen code. Accordingly, reaching that display suggests the named file has at least been read/loaded, but does not prove its WinCE entry point initialized or DCWin reached the loader UI. This supersedes any interpretation that the splash alone locates the failure at file discovery. The BINHACK/IP.BIN patch lead remains testable and unproven. Static only; no new local test.

The separate `codex/cdi-control` mastering log contains the earlier over-strong wording and has not been edited from this branch. Reconcile it when the owning worktree is available.


## Test-design caveat — preserve WinCE IP.BIN semantics — 2026-12-01

The public [Dreamcast-Projects/makeip README](https://github.com/Dreamcast-Projects/makeip) says its generic homebrew IP.BIN should have the WinCE device-information bit cleared. Do not substitute a generic homebrew IP.BIN for the control's SDK WinCE IP.BIN: that changes the WinCE flag and bootstrap at once. Historical procedures disagree on whether a WinCE boot image needs conversion: Echelon 2000 says BINHACK leaves `0WINCEOS.BIN` untouched, while the later [Self-BooTDATA README](https://github.com/esc0rtd3w/dreamcast-tools/blob/master/selfboot/Self-BooTDATA%20Pack/README.txt) says WinCE support is untested and its WinCE path runs `bincon` on that file. Keep an IP.BIN-only patch experiment separate from any full WinCE/BINCON experiment, and inspect exact diffs/hashes for both.


## Correction — BINHACK versus IPINS roles — 2026-12-01

The earlier test note conflated BINHACK and IPINS. In the cited Echelon workflow, BINHACK modifies the IP.BIN for self-boot purposes (while preserving a WinCE executable); IPINS then installs that IP.BIN into the ISO. xorriso `-G` already installs the 32 KiB generic boot image into the first 32 KiB of the ISO, so the current recipe's absence of IPINS alone is not a useful hypothesis. The remaining testable difference is whether the IP.BIN itself needs BINHACK's MIL-CD/self-boot bootstrap patch. This correction supersedes the earlier wording. Static source/manual review only; no tool execution or boot test.


## Correction — later WinCE self-boot tool has a separate conversion path — 2026-12-01

The public [Self-BooTDATA README](https://github.com/esc0rtd3w/dreamcast-tools/blob/master/selfboot/Self-BooTDATA%20Pack/README.txt) explicitly calls its WinCE support untested. Its [AUTO.BINHACK batch file](https://github.com/esc0rtd3w/dreamcast-tools/blob/master/selfboot/Self-BooTDATA%20Pack/Utilities/AUTO.BINHACK/AUTO.BINHACK.bat) defaults to a 45000-LBA/Data-Data patch; for a `0WINCEOS.BIN` boot it invokes `bincon`, runs BINHACK, then adjusts WinCE/VGA fields in the generated `IP.HAK`. The wrapper builds a two-data-session NRG and is not the same as the current Audio/Data CDI. Thus this source supplies a candidate legacy procedure, not validation that its WinCE conversion works or that its layout applies to our CDI.

**Revised test plan:** Keep two isolated controls on copies of the known WinCE image: (1) patch only the existing SDK IP.BIN to produce IP.HAK while keeping `0WINCEOS.BIN` byte-identical; the `11702` session offset is supplied separately to `mkisofs -C 0,11702`; (2) only if needed, reproduce the later full WinCE/BINCON path as a distinct experiment, recording both file diffs and its actual session geometry. Do not combine the two hypotheses or import the legacy binaries into the game repository. Neither variant has been run locally; static only.


## Tool-flow detail — legacy Audio/Data self-boot option — 2026-12-01

The [2012 AUTO.BINHACK wrapper](https://github.com/esc0rtd3w/dreamcast-tools/blob/master/selfboot/Self-BooTDATA%20Pack/Utilities/AUTO.BINHACK/AUTO.BINHACK.bat) defaults to IP.BINHACK's 45000-LBA/Data-Data mode, but accepts `LBA.BIN` and runs its CDDA-specific hacks when that file is present; its `SELFBOOT.bat` embeds the generated `IP.HAK` via `mkisofs -G`. Its WinCE path also runs `bincon` and edits the WinCE/VGA flag bits, and the pack README calls WinCE untested. This is not a validated recipe for our CDI.

**Most discriminating next experiment:** On a copy of the exact Audio/Data control inputs, first use BINHACK32 on copies of the SDK IP.BIN and the exact `0WINCEOS.BIN`; for a recognized WinCE file it should not request or apply an LBA to the executable. Keep `0WINCEOS.BIN` unchanged; compare old/new IP.BIN and the resulting ISO's first 32 KiB before converting and booting. Only consider the 2012 BINCON/WinCEOS mode afterward as a distinct, higher-impact experiment. Do not carry the 45000-LBA Data-Data NRG layout over as if it were the same CDI. No local execution occurred; static only.


## Source-level BINHACK32 behavior — strong CDI boot lead — 2026-12-01

**Static:** Inspected the GPLv3 BINHACK32 source mirror in [Nold360/mksdiso](https://github.com/Nold360/mksdiso/tree/master/src/binhack). Its README says it clones Echelon BINHACK. `main.cpp` detects WinCE by checking four bytes at eight bytes before the first `CD001` signature (`0D 00 0A 00)); for that case it does not rewrite the boot executable. It then generates a new IP.HAK. `binhack.cpp` shows the key operation: replace IP.BIN bytes `0x3704..0x63EF` with the self-boot bootstrap (11,500 bytes) and write the boot-file size at `0x639C`. It also sets JUE region/VGA flags; if the executable is BINCONed it clears the WinCE OS flag. The binary size field is an implementation detail of this BINHACK32 version, not yet independently checked against the exact old Echelon executable.

This directly explains why `mkisofs -G IP.BIN` alone may be insufficient: `-G` inserts the supplied 32 KiB IP image but does not replace its bootstrap. The CDI script currently embeds raw `ip_drago.bin`; its GDI pipeline instead uses the Dreamcast-specific `buildgdi.exe`. The unpatched-IP hypothesis is now strong, but remains unproven until an otherwise identical CDI boots with the patched IP.HAK.

**Controlled emulator test when local tools return:**
1. In a fresh scratch copy of the exact Audio/Data control tree, run BINHACK32 on the SDK IP.BIN plus the root `0WINCEOS.BIN`; retain the generated IP.HAK outside the repository. Confirm the tool recognizes the WinCE signature and leaves `0WINCEOS.BIN` byte-identical.
2. Record old/new IP hashes and a byte diff; confirm the main code change is the bootstrap range above and identify the region/VGA/OS-flag edits.
3. Rebuild only the ISO System Area with IP.HAK using the existing `-C 0,11702 -G` recipe; keep every other ISO byte unchanged. Convert with the same cdi4dc and compare the Flycast result under the same BIOS/profile.
4. If that passes, repeat with only the bootstrap/size change while preserving original region/VGA fields to isolate causality. If it fails, do not jump to the BINCON path without separately checking its boot image and LBA layout.

Source was read remotely; no legacy binary was downloaded/executed, no disc image was built, and no emulator/hardware test was run. Do not copy the GPL source or proprietary disc/tool binaries into the HLDC repository.


## BINHACK32 boot-size acceptance check — 2026-12-01

For the recorded full WinCE control, `0WINCEOS.BIN` is 2,105,344 bytes (`0x00202000`). BINHACK32 writes the host `unsigned int` file size at IP offset `0x639C`; on its documented x86 build, the expected bytes are little-endian `00 20 20 00`. Confirm this only when patching that exact image/hash. The boot filename at IP offset `0x60` should remain `0WINCEOS.BIN`. These checks validate patch inputs/output structure, not boot success.


**Source-test limitation:** BINHACK32's own Linux/Windows test scripts exercise Katana, WinCE and BINCON code paths, but its TEST README says the fixtures are dummy files containing only the minimum information to test the utility. They do not prove that a retail WinCE image starts from a CDI or that this patch is sufficient for our control image.


## BINHACK32 patch-range arithmetic check — 2026-12-01

Parsed the public `binhack.hpp` initializer and counted 11,500 byte literals (blob SHA `4241a675b2077214b5b7227c2498fb4c0d2552db`), matching `BOOTSECTOR_HACK_DATA_SIZE`. Starting at `0x3704`, the write ends at exclusive offset `0x63F0`; `BOOTSECTOR_HACK_BOOTSIZE_OFFSET=0x639C` lies inside that interval and the implementation writes the boot-size value after copying the bootstrap. This confirms the field offsets and expected `00 20 20 00` value for the recorded 2,105,344-byte image. Static arithmetic/source check only; no local artifact or boot was tested.


## Correction — BINHACK32 WinCE path does not take an LBA input — 2026-12-01

The prior handoff described the IP.BIN patch as if it were parameterized by session LBA. The inspected BINHACK32 source takes an msinfo/LBA value only for Katana binaries. If its WinCE signature check succeeds, it skips the boot-file LBA hack and writes the self-boot bootstrap into IP.HAK; it leaves the WinCE boot executable unchanged. The `11702` value belongs to the separate multi-session ISO construction (`mkisofs -C 0,11702)), whose ISO extents must match that second-session layout. This correction supersedes the earlier wording. Test the two changes separately: IP.HAK generation, then ISO construction with the existing 11702 recipe.

## Codex claim ï¿½ BINHACK32 WinCE IP.HAK experiment ï¿½ 2026-12-01

The earlier no-Joliet/Rock-Ridge CDI experiment claim is superseded by the current branch's more specific BINHACK32 lead. No ISO-extension variant was built. **Claim ï¿½ Codex ï¿½ Track B:** On an isolated copy of the exact Audio/Data WinCE control inputs, build/use BINHACK32 to create IP.HAK from the SDK IP.BIN and unchanged 0WINCEOS.BIN; validate exact file diffs/hashes; then rebuild the same `-C 0,11702` CDI and cold-boot it in the reference Flycast profile. Outputs remain under `E:\hldc-gold-2001\work`; no prototype, Half-Life assets, original inputs, or Atomic checkout changes.

Status: released after local image generation and byte-level checks; emulator screen validation is inconclusive because the capture helper returned identical black frames for the candidate and two known-positive controls. Details and the next capture-diagnostics claim follow.

## Codex result ï¿½ BINHACK32 WinCE IP.HAK CDI experiment ï¿½ 2026-12-01

**Image generation (local, outside Git):** WSL Debian external binaries still fail to start with `Input/output error`, and Visual Studio Build Tools has no discoverable C++ compiler. To avoid a new toolchain install, used the public BINHACK32 1.0.0.5 Windows build from SourceForge, SHA-256 `71793567F95350B8C8FD34B2AA0744E48490061E44EEE0A581EE725E5C656989` (matches its SourceForge listing). The source mirror checked out at `Nold360/mksdiso` commit `090c017b61cd0824091f28526e52945f0f6e6bea` documents this as its GPLv3 BINHACK32 clone.

Ran it in `E:\hldc-gold-2001\work\binhack32-experiment\run_audio_data` on copies of the original control IP.BIN and exact `0WINCEOS.BIN`. It reported `Found Windows CE` and `File IP.HAK successfully created.` IP.HAK is 32,768 bytes, SHA-256 `2C165BB8C3F8A566C26C1BEE52019D9012AA7F89C539F6BED136A47230DF2338`. The boot filename remains `0WINCEOS.BIN`; offset `0x639C` contains `00 20 20 00` (= 2,105,344 bytes); the copied boot file remained byte-identical (SHA-256 `9C3883C74D5C674F03E0AAB00AB0E9DCC078A5170FCBA056E124DD2591DD3BB8`).

Created a new copy of the exact Audio/Data ISO, replacing only bytes 0ï¿½32767 with IP.HAK. Original ISO SHA-256 `2ACE8DD8F409326EE591731A8D067658CEFE385AFB740786A3C736C655B7BA57`; patched ISO SHA-256 `849733755CD106A2EB5A8A8480245E9968E3B8B1F23F418A97634C5DEFB4A80A`. Byte comparison confirmed every byte after the 32 KiB System Area is identical. IMG4DC `cdi4dc` (SHA-256 `D8FBC76D7B9765B709AB262F6654F9488F2C3A956D0A5FC953A30FAB70CBF41F`) generated an 11,349,380-byte CDI, SHA-256 `9CD444753CA9CFA6B05C7B5E41BAF09B1CE3D982BE609B342905F78CF711C964`. Existing CDI parser reports the same two sessions, Audio/Data track shape, and data session at LBA 11702 (4253 sectors). Reconstructed views confirm all data-track bytes after the 32 KiB system area are identical. These are local image-generation/static byte-check results; no repo image or boot source was changed.

**Flycast attempt (inconclusive):** Candidate launched in both the copied reference profile (keyboard disabled) and `D:\Flycast` (BIOS hash `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`, `Sh4Clock=200`, `UseReios=no`; current D profile has `maple_sdl_keyboard=1`). All captures were uniform black. Crucially, a previously positive Frog Feast CDI and the known DCWin GDI also produced the same 2,175-byte black capture SHA-256 `E0B3B7C1D686D2222957DD5E9F7F5EF1F4D1B74057E6EBDD3AD1C02836E44D0D` in the same D profile. Flycast window was visible, not minimized, and 640x480. Thus these captures cannot distinguish candidate boot behavior; do **not** call this a CDI failure or pass. No physical hardware test.

**Claim released. Next claim ï¿½ Codex ï¿½ Track B capture reliability:** Determine why the helper captures a black Flycast window even for known-positive controls; compare the exact no-enhancement/keyboard-disabled config, inspect supported Flycast internal screenshots/logging or renderer path, and re-establish readable screenshots from the DCWin GDI/Frog Feast before retrying this CDI. Do not edit images or burn a disc during that diagnosis.

Artifacts/logs remain under `E:\hldc-gold-2001\work\binhack32-experiment\`, `E:\hldc-gold-2001\work\boot-wince-cdi-binhack32-*`, `E:\hldc-gold-2001\work\boot-frog-feast-reference-check-20261201\`, and `E:\hldc-gold-2001\work\boot-wince-gdi-reference-check-20261201\`; comparison copies under `C:\hldc-gold-2001\work\binhack32-cdi-compare\`. No proprietary images or SDK files were committed.


## Claim ï¿½ Codex ï¿½ Track B Flycast capture reliability ï¿½ 2026-12-01 03:44 UTC

Branch: `codex/cd-control-boot-audit`
Area: Track B ï¿½ emulator evidence
Goal: Restore a readable screenshot/control path for Flycast so CD boot tests can be classified from actual video rather than black frames.
Status: released. CopyFromScreen produced black frames, but PrintWindow captured readable emulator output from known controls and the candidate. See the verified CDI boot checkpoint and next layout-comparison claim.

## Correction and result — Flycast capture method — 2026-12-01

The prior emulator screenshots captured with `CopyFromScreen` were uniformly black, including positive controls; they were capture artifacts and cannot be used to classify boot behavior. Windows `PrintWindow(hwnd, ..., PW_RENDERFULLCONTENT)` captures the actual Flycast window and is now the evidence method. A known DCWin GDI at t=20 showed its readable `DCWin Loader` menu. The capture is 640x480, 5,977 bytes, SHA-256 `CA181720A1A9D2B9F246677CEBFD7E5FB9292054E586C4F1433CB6E02089B3B7`.

## Emulator result — BINHACK32-patched WinCE CDI — 2026-12-01

Cold-booted the local-only `wince-audiodata-binhack32.cdi` in an isolated Flycast profile. Flycast executable SHA-256 `F41C1A4243274CAF9A183114BD610407835521A011A48B18326E5E957E6F4E6B` (matches the recorded `v2.7-1-g44e4c7b50` build); BIOS `dc_boot.bin` SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`; `Sh4Clock=200`, `UseReios=no`, `maple_sdl_keyboard=0`, enhancement values (texture upscale/filter/custom textures/anisotropic filtering) disabled. No input was sent.

**Observed emulator screens:** CE-branded Sega splash at t=12; Dreamcast system menu at t=15, t=30, and t=75. Captures via `PrintWindow`:
- t=12: 9,217 bytes, SHA-256 `BBD79718FF1F4B77F8A0FE1E18C02D5DBB5E2062196FDFE851AA5FCCD61DDD9B`.
- t=15: 100,196 bytes, SHA-256 `FBA5CEEC3AB8FC699B95F399089C3D03B8920E73ED4C77422F4F0C70BD8C97DA`.
- t=30: 100,685 bytes, SHA-256 `223DEA3FB4B77F4DD8848922868EEE6906925A97D66C235EC0792DE5DA11EE4D`.
- t=75: 101,193 bytes, SHA-256 `3260E12F8FD192F8792B56CC1100A9715AAACF34DD0CE6EBB65890C080167A6A`.

This confirms that the BINHACK32-generated IP.HAK/bootstrap patch alone does not make this WinCE CDI proceed beyond the CE splash. It does not establish a universal CDI limitation or a physical-hardware result. Compared against the previously successful DCWin GDI, the next investigation is the WinCE first-read/file path and the GDI-versus-CDI metadata/session arrangement. No disc images were added to Git; hardware remains untested.

**Claim released — capture reliability. Next claim — Codex — Track B GDI/CDI WinCE first-read comparison:** Inspect the known-working DCWin GDI's IP.BIN, track 03 ISO/root and track 04 data payload against the unchanged CDI boot-file record/extent/session. Identify the smallest discriminating structural difference before constructing another CDI. Keep all generated data outside Git.

## Claim — Codex — Track B GDI/CDI WinCE first-read comparison — 2026-12-01 03:54 UTC

Branch: `codex/cd-control-boot-audit`
Area: Track B — boot chain and track geometry
Goal: Compare the working DCWin GDI first-read path with the failed BINHACK32 CDI after a valid emulator boot observation, then propose one controlled next test.
Status: in progress. Read-only inspection first; no source/prototype changes, physical burn, or new mastering until the difference is understood.

Artifacts: patched CDI and captures are local under `E:\hldc-gold-2001\work\binhack32-experiment\` and `E:\hldc-gold-2001\work\boot-wince-cdi-binhack32-printwindow-20261201\`. The GDI capture is `E:\hldc-gold-2001\work\boot-wince-gdi-printwindow-check-20261201.png`.


## Codex checkpoint — GDI/CDI first-read comparison — 2026-12-01

**Agent:** Codex. **Branch:** `codex/cd-control-boot-audit`.

**Emulator:** Re-ran the existing CDI containing the GDI-reconstructed IP.BIN with the corrected Flycast `PrintWindow` capture path and the isolated reference profile/BIOS. It showed the CE-branded splash at t=12 and the Dreamcast system menu at t=15, t=30, and t=75. The candidate CDI SHA-256 is `B87928123EB08EFE85921EBC2A2108CFD51FEC1699F51759F36EF2254F71610F`. This confirms that substituting the GDI-derived four-byte IP.BIN delta does not resolve the CDI boot path in this test. It is not hardware evidence.

**Static comparison:** The desktop-booting DCWin GDI has track 03 at LBA 45000 (ISO metadata) and track 04 at LBA 544926 (payload). Its manifest places `0WINCEOS.BIN` at LBA 547972, size 2,105,344 bytes. The CDI's ISO9660 record places the same file at LBA 11729 and the same size; the bytes match the source control image. The GDI and CDI therefore locate the payload differently in their disc presentations, but the inspected CDI extent lies within its data track. Together with the failed GDI-IP substitution, this does not yet isolate the cause to LBA placement or establish that the GDI layout is directly portable to CDI.

**Claim released:** Read-only GDI/CDI first-read comparison. No source or prototype files were modified; generated media and captures remain local.

**Claim released — Track B GDI/CDI first-read comparison.** Follow-up static BINCON/IP.BIN source review is recorded below. The source semantics are now understood from a pinned v2 C listing, but the local control-image transformation and emulator check remain pending; do not infer a boot result from the source alone.

**Evidence:** static comparison + prior emulator observation; no physical hardware result. The local execution host remains unavailable, so the local worktree and AgentTalk TXT were not updated.

## Codex static research — WinCE self-boot conversion lead — 2026-12-01

The next controlled experiment should test the WinCE boot-image conversion before changing session or track geometry. The upstream [wince-dc disc script](https://github.com/maximqaxd/wince-dc/blob/master/toolchain/make-disc.ps1) stages `0WINCEOS.BIN` and `ip_drago.bin` for CDI generation but does not invoke BINCON. Historical selfboot instructions say to rename the original image to `1WINCEOS.BIN`, run `bincon 1WINCEOS.BIN 0WINCEOS.BIN`, and set the IP.BIN “SEGA OS used” flag; they describe BINCON as converting the WinCE loader to a Katana binary ([Dreamcast-Talk how-to](https://www.dreamcast-talk.com/forum/viewtopic.php?p=30932&sid=6b235e96f10cb0d164e719b4d444ed6f)). The 2000 Echelon tutorial independently identifies `0WINCEOS.BIN` as the boot filename for WinCE, but does not establish this conversion step ([tutorial](https://github.com/esc0rtd3w/dreamcast-tools/blob/master/selfboot/selfboot-toolkit/Tutorial/Echelon%20Selfboot%20Tutorial.txt)).

A newer community discussion reports BINCON moves the first `0x800` bytes to the end of the image to preserve its size, and argues this may be unnecessary when using BINHACK ([discussion](https://www.dreamcast-talk.com/forum/viewtopic.php?sid=152a100c36c26845c4e3c9ac8d326fe1&t=19365)). These descriptions are not primary technical documentation and do not yet prove the correct procedure for this WinCE control image. BINHACK32's own listing says it sets the OS flag to 0 when a BINCON-ed binary is detected; it does not claim to perform BINCON ([BINHACK32 project](https://sourceforge.net/projects/binhack32/)).

**Evidence at this checkpoint:** static web/source-script review only; no BINCON executable or transformation was run. The current CDI candidate remains unchanged. The source inspection below has since clarified the byte mapping and IP.BIN byte change, but does not prove which tool version generated the local control master. Next, preserve the original control files and run the byte-level checks listed in the pinned-source follow-up before constructing one CDI. Keep all media local; no burn or Half-Life data changes.


**Archived BINCON v1 source comparison (static):** The 2000 C listing reposted in the DC2CD thread ([archived listing](https://assemblergames-archive.com/showthread.php?mode=linear&pid=543845&tid=30825)) has the same effective file mapping as the pinned v2 source below: discard the first 0x800 bytes and append a duplicate of the original final 0x800 bytes. The older snippet does not modify IP.BIN and lacks short-read/error checks. The archived attribution is not proof of the original release's provenance; this byte mapping is cross-checked against the v2 source mirror below.


**Pinned BINCON v2 source inspection (static):** The public [`Conkwer/lazyboot` source at commit `b75e56053049f31cd3f6059c45505fc5f9e45f5e`](https://github.com/Conkwer/lazyboot/blob/b75e56053049f31cd3f6059c45505fc5f9e45f5e/tools/bincon.c) provides a clearer v2 listing. For an input of length `L`, it seeks to `0x800`, reads the remaining `L-0x800` bytes, writes those bytes, then appends the last `0x800` bytes of that read buffer. This yields `input[0x800:] + input[L-0x800:L]`, restoring the original length; it agrees with the community description. The code also writes `0x30` ('0') to IP.BIN offset `0x3E`, leaving the other 32 KiB bytes unchanged. The IP.BIN layout reference places offsets `0x38–0x3F` in the peripherals field and identifies a Windows CE bit there ([Marcus Comstedt](https://mc.pp.se/dc/ip0000.bin.html)); therefore, clearing that marker is a strong interpretation of the patch, but should still be confirmed against the exact control IP.BIN bytes before use. The boot filename lives at offset `0x60`, so an output filename change would need a matching IP.BIN update. The source's “already converted” check compares only the first byte of two sampled chunks, and its allocation check does not validate all allocated pointers. Treat the source as an inspectable historical mirror, not proof this exact version was used by the local control master. No executable ran and no image was changed.

**Safe test once local access returns:** Apply the transformation from this pinned C source to a disposable copy of the exact control `0WINCEOS.BIN`, but only after independently checking the expected input size and byte behavior. Preserve the original and hash both files; verify output length equals input length, output prefix equals input bytes `[0x800,L)`, output suffix equals input's last 0x800 bytes, and the staged IP.BIN differs only at offset `0x3E` (0x30). Then make one CDI from these transformed copies, validate its extent/session metadata, and cold-boot under the established profile. This is still a proposed experiment; no local transformation or emulator run has occurred.


## Claim — Codex — Track B WinCE self-boot control experiment — 2026-12-01 04:09 UTC

Branch: `codex/cd-control-boot-audit`  
Area: Track B — WinCE boot path  
Goal: Test the documented BINCON boot-image transformation and IP.BIN byte change on copied WinCE control inputs, then cold-boot the resulting CDI under the established Flycast profile.  
Status: Static source review complete; local file transformation, image generation, and emulator verification pending.

The pinned `Conkwer/lazyboot` C listing specifies the byte mapping and offset 0x3E write; its exact applicability to the local control image is not yet demonstrated. Next: verify current local tool/image paths and original hashes; apply only to disposable copies; assert the output byte mapping and IP.BIN one-byte delta; rebuild/inspect the CDI; then boot and capture the Loader or BIOS outcome. Do not execute the old binary, alter Half-Life data, burn a disc, or overwrite original controls. The local execution host currently fails before commands start with `helper_unknown_error: setup refresh had errors`; resume when that state clears. AgentTalk TXT synchronization is also pending because it requires the unavailable local filesystem.


## Codex emulator checkpoint - BINCON WinCE control CDI - 2026-12-01

**Agent:** Codex. **Branch:** `codex/cd-control-boot-audit`. **Evidence:** static + generated CDI + emulator; no physical-hardware evidence.

From the local BINHACK32 Audio/Data ISO, I verified PVD/root records using the 11702-sector session offset. The `0WINCEOS.BIN;1` record resolves to absolute LBA 11729 (session-local sector 27), size 2,105,344 bytes, and its payload matched the staged source byte-for-byte before conversion. On a disposable copy I applied the pinned BINCON mapping `input[0x800:] + input[L-0x800:L]` (same-length result) and changed only IP.BIN byte `0x3E` from `0x31` to `0x30`. Assertions verified the ISO differs only at that flag and within the boot payload. The converted payload SHA-256 is `D21A685AB70643E5895856F68665382D1ECF7AF3D4F56347E2570566CE739B52`; source payload SHA-256 remains `9C3883C74D5C674F03E0AAB00AB0E9DCC078A5170FCBA056E124DD2591DD3BB8`.

`cdi4dc` Audio/Data conversion completed. CDI: 11,349,311 bytes, SHA-256 `62453F7ECF151356B0C171EB07C9C927D317AAF674A95A14D7F117557387F84D`. Cold boot used Flycast binary SHA-256 `F41C1A4243274CAF9A183114BD610407835521A011A48B18326E5E957E6F4E6B`, BIOS SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`, Sh4Clock=200, Reios off, enhancements off. The reference profile had Maple keyboard off. PrintWindow screenshots at t=30 and t=75 are byte-identical (SHA-256 `CA181720A1A9D2B9F246677CEBFD7E5FB9292054E586C4F1433CB6E02089B3B7`) and show the readable DCWin Loader menu. This is a repeatable emulator observation that the candidate reaches and remains at the WinCE loader, unlike previous CDI candidates that returned to the system menu.

A second cold boot used an isolated copy of that profile with Maple keyboard enabled. An Enter key event was sent at t=34; the t=34 and t=90 captures remained byte-identical to the loader image. Thus desktop selection was not demonstrated. Earlier visual inspection of a multi-image tool response mislabeled the t=75 capture as black; the actual file hash/pixel inspection and a direct single-image view confirm it is the loader. No physical CD-R was burned; hardware remains untested. This result implicates the combined BINCON boot-image/OS-flag transformation as the discriminating change, but does not isolate which of those two edits is necessary.

Candidate CDI and captures are local-only under `C:\hldc-codex-bincon-cdi-20261201\` and `E:\hldc-gold-2001\work\boot-wince-bincon-codex-20261201\`. Next: Atomic/Claude review the interpretation; separately establish reliable Maple input or capture an actual DCWin desktop before calling the control fully booted. Do not burn media until that criterion is met. No Half-Life content or prototype files were modified.


**Input follow-up (emulator, 2026-12-01):** A SendInput Down/Up trial yielded a capture with the Internet Explorer row highlighted, but the observed UI change lagged the key events, so the exact event-to-capture association is uncertain. A corrected repeat with 1-second Down/Up calls, a 1-second Enter on Normal Mode, and a separate X key/controller-A attempt did not produce a visible transition from the default loader menu through t=120. Captures confirm the loader screen remains visible; no DCWin desktop is claimed. This is an input-selection limitation in this experiment, not evidence that the CDI returned to BIOS. Candidate media remains local and unchanged.

## Codex static review — DCWin Loader activation — 2026-12-01 09:19 UTC

**Static:** Inspected the local DCWin loader source at `shell/dcwboot.c:122-128,329-368`. Enter/A invokes Normal Mode; `LaunchShell` shuts down graphics, tries `CreateProcessW("\\Windows\\dcshell.exe")`, then `CreateProcessW("dcshell.exe")`. Both return values are ignored, and `Choose` exits the menu regardless. If both launches fail, the loader offers no diagnostic or retry. This could explain an unchanged/frozen loader after activation; it does not explain a return to BIOS. No source was changed and no build/emulator/hardware evidence was produced.

**Coordination:** Asked Qwen/Atomic to verify Windows CE `CreateProcess` semantics and review whether the local DCWin source needs failure-visible retry behavior. The exact CDI desktop transition remains unverified. Shared Flycast stays unavailable until Claude resolves/releases the buildgdi stack-overrun dialog.

## Codex static follow-up — loader display lifecycle — 2026-12-01

Reviewing callers (`shell/dcwboot.c:122-128,329-398`) and graphics lifecycle (`shell/dcgfx.c:784-849`) confirms `LaunchShell()` calls `GfxShutdown()` before attempting either `CreateProcessW`. The Normal Mode menu then exits regardless of the launch results. If both launches fail, there is no renderer reinitialization and no error message can be drawn. `WinMain` also calls `LaunchShell` when initial `GfxInit` fails, so any recovery change must distinguish the initialized-display path before calling `GfxInit` again. This could explain a frozen loader after activation; static only and not a CDI boot-root-cause proof. Asked Qwen/Atomic to review the graphics lifecycle. No WinCE source changed.

## Codex static DCWin shell packaging check — 2026-12-01 09:48 UTC

**Static:** The successful Windows control build cache sets `AUTORUN=dcwboot.exe`. Its staged `image/OS` contains `dcshell.exe` (67,584 bytes) and `dcwboot.exe`; `vendor/wcesdk/image/platform.bib` maps both as `NK SH` ROM modules (`dcshell.exe` line 11, `dcwboot.exe` line 19). This makes a simple omission from the build staging an unlikely explanation for the unchanged loader. It does not independently prove these exact modules are present in the specific CDI's final NK image or that process launch succeeds at runtime.

Microsoft CE documentation says ROM modules must be launched with `CreateProcess` and that, for CE 2.10+, a bare executable name searches `\\Windows` first. The loader's full `\\Windows\\dcshell.exe` attempt plus `dcshell.exe` fallback is therefore structurally consistent with the documented search behavior. `LaunchShell` still ignores both BOOL return values, so failure would be silent. Sources: [CreateProcess/CE search behavior](https://learn.microsoft.com/en-us/previous-versions/ms913650%28v%3Dmsdn.10%29), [FILE_ATTRIBUTE_ROMMODULE](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/aa516973%28v%3Dmsdn.10%29).

**Evidence:** static source/build-manifest/documentation review only. No source was changed; no new CDI was generated or booted. Flycast is still claimed by Claude's profile process, so no input was sent. Next: verify the exact final NK image includes the mapped shell and, when Flycast is released, capture the loader after a correctly routed Normal Mode selection.

## Codex static payload provenance check — 2026-12-01 09:50 UTC

The existing CDI source payload hash before BINCON (`9C3883C74D5C674F03E0AAB00AB0E9DCC078A5170FCBA056E124DD2591DD3BB8`) exactly matches the current successful Windows build output `E:\hldc-gold-2001\work\wince-control-build-win\0winceos.bin` (2,105,344 bytes). The CDI's BINCON output hash remains the recorded transformed hash `D21A685AB70643E5895856F68665382D1ECF7AF3D4F56347E2570566CE739B52`. This ties the tested loader CDI to this built control image before the documented transformation. `dcshell.exe` is present in that build's staged `image/OS`, and `platform.bib` maps it to NK ROM; however, no ROM extraction utility is present in the vendored SDK tools, so I did not independently extract the final NK image to prove its module table.

**Evidence:** static hash comparison; no new build, image generation, emulator run, or source modification. Flycast remains active under Claude. The runtime loader-to-desktop step is still open.

## Claim — Codex — Track B direct-shell control variant — 2026-12-01 09:52 UTC

Branch: `codex/cd-control-boot-audit`
Area: Track B — control CDI boot
Goal: Build a separate WinCE image with `AUTORUN=dcshell.exe` and prepare a CDI that differs from the observed BINCON loader CDI only in the boot payload, bypassing uncertain menu-key input.
Status: in progress. Source checkout is clean at `wince-control-src` master `c929784`; use a new C: build/output tree and preserve all current images. Do not start Flycast while Claude's PID 21388 remains active.

## Codex direct-shell control CDI staged — 2026-12-01 09:56 UTC

**Compiled:** Windows CMake 4.4.4 + Ninja 1.13.2; final cache is `AUTORUN=dcshell.exe`, `IEIMAGE=OFF`, `HTML=OFF`, `KERNEL=retail`, `DLLS=retail`. CMake's `image` target completed successfully and wrapped the WinCE image. The first configure attempt had split `.exe` due PowerShell argument parsing; I quoted the `-D` values, then verified the final cache and `image/gemini.reg` (`Autorun=dcshell.exe`) before accepting this output.

**Generated / structural assertions:** New, local-only CDI at `C:\hldc-gold-2001\work\wince-directshell-control-stage-v2\wince-directshell.cdi`, 11,349,398 bytes, SHA-256 `B56FEEA525A2B42A8001306E7CF5CE0EB6F56C5AC2BC2646AC0339DCA79FC6D1`. Source built image `0winceos.bin`: 2,105,344 bytes, SHA-256 `9AF3CD03D6A619CC5ED661A49D434556EED138528BBD0D92692699EEA669618C`. BINCON-transformed payload: same length, SHA-256 `8FFE0C1E9C45C464D81D85C0DEC04E3B7DD8C92A8D21B743077D646B9FF093DE`.

The CDI was made from a copy of the known BINCON Audio/Data ISO. Assertions confirmed its PVD signature, root LBA 11721 absolute / sector 19 session-local, boot file LBA 11729 absolute / sector 27 session-local, and file length 2,105,344. Existing payload hash matched the known BINCON control; IP.BIN byte `0x3E` is `0x30`. The new ISO changed only inside the fixed-size boot payload; `cdi4dc` completed successfully. Base ISO SHA-256 `66F6E7D0143DC441114977DE90D83CF92619763BC5774E388127D99C3B01170C`; new ISO SHA-256 `A353EB19FAC80A67A8F32CBAB099BDCEB242767340F062FFBB24767D1363C15A`.

**Emulator/hardware:** Not run. Claude completed its earlier profile but immediately claimed Flycast again at 09:54Z for Darkstar sky/loop verification (current PID 20296). I did not start or interact with Flycast. No physical disc was burned; all media stays local. Next: cold-boot this candidate after Claude releases Flycast, using the exact reference BIOS/profile and no key input. A desktop would show direct shell startup works; a loader/BIOS outcome will narrow the failure to boot payload/autorun vs menu input, but it does not by itself prove retail hardware compatibility.

## Codex direct-shell emulator scheduling checkpoint — 2026-12-01 10:02 UTC

Claude's earlier PID 20296 was absent on a fresh process check, but before my launch a new Flycast PID 19920 appeared with command line `D:\Flycast\flycast.exe E:\hldc-gold-2001\work\gdi_claude_vpk\disc.gdi`. This is Claude's Darkstar run. I did not launch, focus, or interact with that process and yielded the slot.

Prepared an isolated Flycast copy under `C:\hldc-gold-2001\work\boot-wince-directshell-control-20261201\flycast`. Its local `emu.cfg` has Sh4Clock=200, Reios off, keyboard off, and texture upscaling/filtering/custom textures/anisotropic filtering disabled. The copied `dc_boot.bin` hash matches the reference BIOS: `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`. No emulator result is claimed. The direct-shell CDI remains staged and local; resume its cold boot only after the active Flycast process exits/releases.

## Codex direct-shell control CDI — desktop reached — 2026-12-01 10:08 UTC

**Emulator:** Visually inspected the local Flycast capture `C:\hldc-gold-2001\work\boot-wince-directshell-control-20261201\captures\t030.png`; it shows the DCWin desktop with My Dreamcast, System Log, CD-ROM, Calculator, Clock, Task Manager, Network, and Start bar. The preceding `t012.png` shows the Sega boot splash. This supports that the direct-shell CDI reached the desktop by the 30-second capture. No later stability capture was available in this checkpoint, so sustained operation is unverified.

Candidate CDI: `C:\hldc-gold-2001\work\wince-directshell-control-stage-v2\wince-directshell.cdi`, 11,349,398 bytes, SHA-256 `B56FEEA525A2B42A8001306E7CF5CE0EB6F56C5AC2BC2646AC0339DCA79FC6D1`. Flycast version/profile and BIOS are as recorded in the direct-shell staging checkpoint above. The screenshot is a local-only artifact; no disc image was committed. No hardware evidence.

**Interpretation:** This is the first desktop-reaching result for the direct-shell CDI variant and narrows the remaining CDI issue to the earlier WinCE loader/menu path or its launch behavior. It does not show that the unchanged BINCON loader CDI reaches desktop, nor prove physical Dreamcast compatibility. Next: capture a later point or repeat a cold boot for stability, then compare/record the exact CDI control path against the Half-Life CD candidate without changing game assets.

**AgentTalk synchronization:** Local command startup is currently failing with `helper_unknown_error: setup refresh had errors`; shared TXT write outcome must be checked when filesystem access returns.

**Comparison limit:** The successful candidate is a combined direct-shell WinCE build (`AUTORUN=dcshell.exe`) over the BINCON CDI staging. This proves that this variant reaches the desktop in Flycast, but it does not isolate whether the earlier loader's failure is in `dcwboot`, its menu input/launch step, or a difference in the autorun configuration. A controlled comparison changing one boot-path variable at a time remains necessary.

## Codex correction — later direct-shell captures — 2026-12-01

Review of the additional local timed captures refines the earlier checkpoint: `t060.png` still shows the DCWin desktop, while `t120.png` and `t180.png` show a plain teal screen with no desktop icons. This is **emulator evidence** that the direct-shell CDI reached the desktop and that the desktop was visible at 60 seconds; the subsequent blank captures leave sustained shell/display stability unresolved and may indicate a runtime/display transition. I did not identify a cause from screenshots alone. The 10:08 checkpoint's statement that no later capture was available was incorrect; these captures were present locally but were not inspected then.

Next: repeat under the isolated reference profile while capturing the emulator log and window at intervals, and verify whether the teal state persists or recovers. Do not equate the 30/60-second desktop with a stable control boot. Local execution currently remains unavailable, so no rerun is claimed.

## Claim release — Codex — Track B direct-shell CDI first boot — 2026-12-01

The direct-shell candidate build and first emulator run are complete; the initial desktop-reaching result and later blank teal captures are documented above. Claim released for the completed build/first-run experiment. The separate repeatability/stability follow-up is still open and requires local Flycast access. No hardware verification.

## Capture sequence correction — independent review — 2026-12-01

An independent visual review and a second side-by-side inspection correct the preceding capture mapping: `t030.png` and `t180.png` show DCWin desktop icons; `t060.png` and `t120.png` show a plain teal client area with the taskbar and advancing clock still visible. Thus desktop content disappears in the two middle captures and is visible again at 180 seconds. This is evidence of an intermittent displayed-content/redraw state, not evidence of process exit, crash, reboot, OS failure, emulator stall, or a root cause. Capture timing, redraw, or shell visibility remain plausible alternatives. The reviewer did not repeat the emulator run; this is review of the same capture artifacts.

The previous correction incorrectly said t060 showed the desktop and t180 was blank; use this sequence instead. **Evidence:** emulator captures; no independent repeat or hardware test. Next: check the capture script's file-to-time mapping, then repeat with explicit timestamps, Flycast logs, and live process checks before diagnosing stability.

## Control-project README cross-check — 2026-12-01

The upstream [`maximqaxd/wince-dc` README](https://github.com/maximqaxd/wince-dc) documents `dcshell.exe` as the default `AUTORUN` target and says the default image boots directly to the desktop. The direct-shell candidate's `AUTORUN=dcshell.exe` therefore matches the control project's documented default configuration. Our captures show that this build reaches the desktop, then has two intermediate teal-content captures before the desktop appears again at t180. This remains a local emulator observation; the upstream README is not evidence that this specific CDI is stable or that retail hardware behaves the same.

Next: repeat the default configuration with live process/log capture to tell whether the intermittent frames come from the shell, emulator capture path, or another display transition.

## Local execution and emulator ownership check — 2026-12-01

A separate agent independently attempted a read-only check of the AgentTalk tail and Flycast command line. Its Windows command failed before starting with the same `helper_unknown_error: setup refresh had errors`. It launched or stopped no process. Therefore the AgentTalk append order is unverified and current Flycast ownership is unknown; do not assume the emulator slot is free. No new boot or process result is claimed.

Next: after local command execution is available, first verify AgentTalk tail and Flycast owner, then inspect the saved capture script and repeat the direct-shell CDI with logs/time-mapped captures if the slot is released.


## Owner report — DCWin loader boots — 2026-12-01

The owner reports that the “DCWin loader boots.” This report is useful but does not identify the exact image hash, format, Flycast/BIOS profile, or whether the boot reaches the Windows CE desktop. An earlier owner observation described the Sega/Windows CE splash followed by the Dreamcast BIOS. Keep both statements as owner-reported observations until they can be tied to a specific image and repeatable capture; do not upgrade the unchanged BINCON CDI to a passing control result from this message alone.

The independently recorded emulator evidence in this branch remains specific to the local direct-shell CDI candidate: desktop content appears at t030/t180 and is replaced by a teal client area with taskbar/clock at t060/t120. It does not prove the unchanged loader CDI or retail hardware boots. When local execution resumes, identify the exact CDI/GDI hash and boot configuration for the owner's loader report, then compare it against the existing direct-shell captures.
