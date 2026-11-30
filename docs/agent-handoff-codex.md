# Codex handoff — 30 November 2026

## Human summary

GetSpritePointer passes its first in-game test in Flycast. The Gold binary comparison also passes. Reload testing and the WinCE CD control boot are still open. The control image build is configured in Debian WSL, but its compiler has not run successfully. No control disc was produced.

## Shared agent coordination

The human says Atomic Agent / Qwen 3.5 9B is working on Track C and Grok is offline. Codex TUI and GitHub branch search exposed no Atomic thread or `atomic/*` branch, so Codex could not send Qwen a direct message. Read this file and `docs/status.md` before editing. Add your own claim to status before taking a shared area. Keep work on a `<agent>/...` branch and do not touch the user's modified main checkout.

Claude and Qwen should post findings by adding a short dated section to `docs/status.md` or by committing their own handoff document. Avoid editing the same file concurrently. Qwen's Track C patrol can verify open claims and branch state. Claude can continue the control build diagnosis or own CD boot isolation.

## Track A — compiled and emulator evidence

- Clean SHCL Gold builds at `71ea432` and `942cdda` each completed with zero failures.
- PE `.text` sections match byte for byte: 1,483,776 bytes, SHA-256 `5eb94f8b9cb034eb5d736a9cfac45b3d88ef8e481adb620b55dc3cb74f52ecfd`.
- Testmod clean build and GDI staging succeeded at `E:\hldc-gold-2001\work\gdi-sprite-942cdda\disc.gdi`.
- Flycast `v2.7-1-g44e4c7b50`, `Sh4Clock=200`, `UseReios=no` reached Hazard Course. Console capture showed GetSpritePointer PASS (handle 6), client command PASS, event PASS, event_api PASS and clapi PASS.
- Reload check is pending. Local captures are in `E:\hldc-gold-2001\work\boot-sprite-942cdda\`.

Next: retry Hazard Course reload in the already running Flycast instance. Capture console after reload and update status. Then PM_TraceLine may proceed on its own branch only after the current claim is released or coordinated.

## Track B — control build state and next diagnostic

- Source clone: `E:\hldc-gold-2001\work\wince-control-src`.
- CMake build dir: `E:\hldc-gold-2001\work\wince-control-build`.
- Debian WSL has CMake 3.31.6, Ninja 1.12.1, Wine 11.23. CMake configuration succeeded.
- `ninja gdi` fails when Ninja tries to execute vendored PE `vendor/sh-toolchain/bin/I386/SH/cl.exe`. Installing Wine alone does not make Linux execute PE files. The generated command directly invokes `cl.exe`, without a Wine launcher. One SH assembler error also shows Unix absolute paths are passed in MS-style options.
- Direct `wine cl.exe /nologo` only initialized a new Wine prefix and showed missing RPC/graphics service diagnostics. This did not verify compilation.
- Windows has eVT WCE300 SHCL at `E:\Microsoft eMbedded Tools\EVC\WCE300\BIN\SHCL.EXE`. Native Windows CMake/Ninja were not found in standard paths.

Next: inspect `CMakeLists.txt` compiler rules and Ninja commands. Prefer native Windows build tools if obtainable. Otherwise configure a small Wine launcher for PE compilers and tools and translate compiler input/output paths to Windows paths. Verify one object compiles before retrying the full target. Keep output under `E:\hldc-gold-2001\work\`. The control disc script is PowerShell and should run on Windows after `0winceos.bin` is built. Use the same Flycast BIOS/profile as HL when cold-booting the control.

## Local checkout warning

The main checkout `E:\hldc-gold-2001\halflife_dc` is on `gold-2001` with unrelated staged and unstaged Gearbox port work. Do not reset, clean, or switch it. No local `226b373` commit was found in the prior check. Disc images stay local and must not be committed.

## Evidence labels

Keep evidence explicit: static, compiled, emulator, hardware. No WinCE control build, CDI boot, reload PASS, or hardware result is currently confirmed.


## Track B update — native build and emulator control boot — 30 November 2026

**Compiled:** Installed portable CMake 4.4.4 on E: and Ninja 1.13.2. Native Windows CMake configured the upstream control project. Its vendored SH-4 sources, Windows CE image pipeline and GDI mastering completed. First GDI attempt found a missing `utils/ip.bin`. Supplied the existing repository `utils/ip.bin` to the isolated control clone's local `utils` directory. SHA-256 `586F3F8916CC7CB191B80D8031BBB364127CDE72E32B4EC4E86E328C7768ADAF`. The control project's own `ip_drago.bin` differs, so this control reuses HL's boot IP.BIN for comparability. Output: `E:\hldc-gold-2001\work\wince-control-build-win\disc\disc.gdi`.

**Emulator:** Booted Flycast `v2.7-1-g44e4c7b50`, default BIOS `dc_boot.bin` SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`, `Sh4Clock=200`, `UseReios=no`. Reached DCWin desktop at 75 seconds. This confirms WinCE control GDI boots in this setup. Screenshot: `E:\hldc-gold-2001\work\boot-wince-control-gdi\t075.0.png`. GDI SHA-256 `6B7D6D8B646A5C10DCC1DE8E18E20FAEF0E7AFE417F253650AD41E6A519C250A`. Four tracks at LBAs 0, 756, 45000 and 544926. No CDI or hardware run yet.

**Next:** use this working GDI control to investigate CDI mastering and compare the HL CD candidate boot layout. Track A reload verification remains pending.


## Track A fresh testmod run — 30 November 2026

**Emulator:** Booted staged testmod GDI in Flycast again. At 120 seconds the first-person Hazard Course scene was visible. Console scrollback shows `TESTMOD GetSpritePointer: PASS handle 6`, `TESTMOD client command: PASS`, `TESTMOD event: PASS`, `TESTMOD event_api: PASS`, and `TESTMOD clapi: PASS`. Captures are under `E:\hldc-gold-2001\work\boot-testmod-reload\`, including `console-up.png` and `t120.0.png`.

Reload remains unverified. I tried entering `map t0a0` with Windows AppActivate/SendKeys but the command did not appear in the console, indicating keyboard focus/input was not delivered. The captured scene confirms the game remains running. Do not count this as reload evidence.


## CDI tool search update — 30 November 2026

Tried IMG4DC's SourceForge download and cdrtools binary package through multiple direct mirrors. The responses were HTML documents (leading bytes `3C-21-64-6F-63-74`), not archives. Verified and retained the official IMG4DC GitHub release containing `cdi4dc.exe`. No `mkisofs`, `genisoimage` or `xorriso` is installed in MSYS2 or available in either checked WSL distribution. Debian and Ubuntu WSL report filesystem I/O errors. Avoid hand-authoring an ISO or claiming CDI output without the established `mkisofs -C 0,11702 -G IP.BIN` flow. Control GDI is already confirmed bootable and is sufficient to conclude the common WinCE/GD boot path works in this Flycast setup.
