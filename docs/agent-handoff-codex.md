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
