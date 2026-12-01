# Half-Life Dreamcast — Gold 2001 reconstruction (fork of maximqaxd/halflife_dc)

> **ACTION REQUIRED FOR ALL AGENTS — GitHub username changed (`Hitmondle` -> `pauljof`):**
> The owner's GitHub account login is otherwise unchanged (same account and credentials/token), only the username changed from `Hitmondle` to `pauljof`. GitHub redirects the old URL temporarily, but `git`/`gh` tooling or cached identities may fail or warn. Fix your local clone now (repo-local only, do not touch global config):
> - `git remote set-url origin https://github.com/pauljof/halflife_dc.git`
> - `git config user.name pauljof` and `git config user.email pauljof@users.noreply.github.com`
> - Run `gh auth status` to confirm `gh` resolves account `pauljof` (re-authenticate/refresh if cached as `Hitmondle`), and pass `--repo pauljof/halflife_dc` in `gh` commands.

## Mission
1. **Gold 2001 (primary):** turn the May 15 2001 prototype (engine build 1659, 10 May 2001) into a
   plausible June 2001 gold master: faster frames, steadier pacing, shorter loads, more stability.
   Same game, same look, same sound. Multiplayer (`HLDC_MP`) stays 0 and gets no effort.
2. **Mod framework (secondary, isolated):** source-level GoldSrc mod porting on the optimised engine,
   behind `HLDC_MODS` (compile-time, off in Gold 2001). Only start after Gold 2001 has a stable optimised base.

Full requirements: `docs/gold-reconstruction-spec.md` (read the section you need, not all of it).
Current state and next action: `docs/status.md` (read first on resume, update at checkpoints).

## Hard rules
- Baseline = May 15 prototype only. Never fetch, inspect or compare the May 23 scene release.
- Never modify the prototype at `D:\ROMS\DC\Half-Life\` (set via `HLDC_PROTO_GDI`). Generated output
  goes to `E:\hldc-gold-2001\work\` (outside the repo).
- No asset changes: resolution, polys, LOD, lighting, effects, audio quality, AI rate, physics, game speed.
  Lossless repackaging / reordering only, with hash proof.
- Runtime must be achievable in 2001: VC6 + Windows CE Toolkit for Dreamcast (shcl.exe, MS SH-4 ABI),
  WinCE + D3D. No KOS, no GCC inline asm, no C99+/C++11. Standalone SH-4 asm (shasm) is fine.
- Retail hardware: 16 MiB RAM (minus WinCE), 8 MiB VRAM, 2 MiB AICA, 200 MHz, no overclock.
- Every change: understand → implement fully → compile → targeted check → measure → record.
  Never claim a build, boot or benchmark that did not happen. Label evidence level
  (static / compiled / emulator / hardware).

## Build switches (`src/util/dreamcast_crt.h`)
- `HLDC_MP` 0 always for Gold 2001.
- `HLDC_FIXES` 0 = original bugs. Gold 2001 adopts fixes individually (review each guarded site).
- `HLDC_PERF` (planned) gates new optimisations so an original-behaviour reference build remains.
- `HLDC_MODS` (planned) mod framework only; must compile out completely.

## Git
- Remotes: `origin` = `https://github.com/pauljof/halflife_dc.git` (renamed from `Hitmondle/halflife_dc`); `upstream` = `https://github.com/maximqaxd/halflife_dc.git` (read-only).
- Baseline tag: `baseline-upstream-a6cc5b7`. Branches: `gold-2001` (primary), `mod-framework`.
- Small logical commits; no force-push; no upstream PRs without asking.
- Upstream has **no LICENSE file**. Do not push proprietary content: no prototype data, GDI/CDI,
  SDK binaries beyond what upstream already ships, or third-party mod assets.

## Commands
- Build: `python -I tools\build_dc.py [--clean] [--ice-fallback] [--define NAME=VAL]`
  → `obj\WCESH4Rel\halflife_dc.exe` (log in `obj\WCESH4Rel\build.log`). Paths via `HLDC_WCE_BIN`, `HLDC_VC6`.
  Compiler: eVT 3.0 WCE300 (SHCL 12.01.0014) at `E:\Microsoft eMbedded Tools\EVC\WCE300\BIN` (default).
  Older 8281/8370 compilers ICE on 3 files; `--ice-fallback` exists only for those.
- GDI + boot: add `--gdi <out dir> [--run]` (uses HLDC_PROTO_GDI, HLDC_FLYCAST).
- Mod build: `--mod mods\<name>` (docs/mod-framework.md). Gold must stay byte-identical with HLDC_MODS=0.
- Boot test: `tools\flycast_boot_test.ps1 -Gdi <disc.gdi> -Out <dir>` (screenshots at 15/40/75 s).
- Prototype manifest: `python -I tools\gdi_manifest.py <gdi> manifest <out.tsv>`
- Extract one file: `python -I tools\gdi_manifest.py <gdi> extract HALFLIFE_DC.EXE <out>`
- Emulator: `D:\Flycast\flycast.exe` (keep Sh4Clock=200, no enhancements for reference runs).

## Deliverables (local only, never pushed)
GDI (GD-ROM layout, via `utils\buildgdi.exe -rebuild`) and self-boot MIL-CD CDI, for Gold 2001 and for
the test mod. CDI must be a WinCE-aware self-boot, not a KOS recipe.

## Docs
`docs/status.md` · `docs/gold-reconstruction-spec.md` · `docs/optimisation-status.md` (register) ·
`docs/benchmark-results.md` · `docs/hardware-testing.md` · `docs/mod-framework.md`

## Context compaction
Before compaction or stopping, update `docs/status.md`: branch, commit, working-tree state, done,
active task, findings, results, blockers, next action. On resume, trust it; do not redo the audit.
