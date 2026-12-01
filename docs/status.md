## Claim — Codex — 2026-12-01 00:15 UTC
Branch: `codex/mod-wav-bounds` (based on `claude/mod-wav-loops` at `83e241f`)
Area: Track B — mod WAV parser bounds
Goal: Keep HLDC_MODS WAV parsing inside the declared RIFF and loaded-file bounds while preserving Gold code.
Status: source change committed; static review only; compile/runtime checks pending.

## Codex checkpoint — mod WAV RIFF bounds

The mod build previously accepted a standard RIFF size bounded by `file_size - 8`, then parsed until
`riff_size + 12`. RIFF size excludes the first eight bytes, so this could walk four bytes beyond the
file and attempt another chunk header at EOF. The mod-only parser now uses `riff_size + 8`, rejects
truncated chunk headers/payloads/padding, and requires a format and non-empty data chunk. The Gold
(`HLDC_MODS=0`) path is unchanged by preprocessor guards.

Source commit: `3e5190a2b38b01579e25f67eb1618b5d22ae0fe8` (`Bound mod WAV parsing to the RIFF chunk`).
RIFF size rule: [Microsoft Learn — decoding audio](https://learn.microsoft.com/en-us/windows/win32/medfound/tutorial--decoding-audio).

Evidence: **static**; no SHCL compile, testmod build, Flycast run, or hardware test was possible because
local command startup is failing. Next: fetch this branch into a clean local worktree, inspect the diff,
run clean Gold identity comparison and mod build, then exercise valid WAV chunk orderings, odd-sized
chunks, exact EOF, truncated headers/payloads, negative/oversized RIFF lengths, and loop-size boundaries.
Coordinate with Claude before integration; this is a parallel candidate branch and does not modify
`claude/mod-wav-loops`.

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


## Codex static follow-up — loop-size headroom

The candidate branch sets `MAX_SOUNDFILE` and `HLDC_MAX_LOOPDATA` to the same 131072-byte limit. Because the file limit includes RIFF headers and cue/format chunks, an audio data chunk at the full 131072-byte limit cannot pass the file-size guard. The documented/current ~110 KB ambience loops still fit, but the stated 128 KB payload ceiling is not actually reachable. Review the intended ceiling and available temporary RAM before adjusting it; no change made in this checkpoint.

Evidence: **static arithmetic**. No target build, memory measurement, or asset corpus test.


## Codex static follow-up — cover cached WAV ingress

A source-reference scan found two additional `S_LoadDSoundBuffer` calls in `S_CacheSoundRecord`, which receives an explicit byte count and bypasses `S_LoadSound`. The shared mod-only `S_IsValidModWav(data, size)` now guards both cache paths as well as `S_LoadSound`; the Gold `#else` branches preserve their original conditions/calls. Commits `2edd5e2`, `8575b75`, and `1268ca3` refine the initial RIFF-bounds commit. The branch remains a candidate based on Claude's WAV-loop work and does not modify that branch.

Evidence: **static source inspection** only. The local SHCL build and `.text` identity comparison are still required; no target or hardware result.


## Codex environment checkpoint — 2026-12-01 00:22 UTC

Local execution remains unavailable: `exec_command` fails before PowerShell startup with `helper_unknown_error: setup refresh had errors`, including when explicitly targeting the known repository path. The managed worktree operation also failed because this task's cwd is `E:\` (not a Git checkout): `fatal: not a git repository`. No worktree was created; do not retry that operation from this task. GitHub API access remains available. Local SHCL build, Gold identity check, and Flycast boot remain pending.


## Codex static Gold-guard check — 2026-12-01 00:25 UTC

Compared `src/audio/audio_mgr.cpp` on `claude/mod-wav-loops` (`b490941`) with this candidate (`da6c531`) after selecting the `HLDC_MODS=0` branches and removing whitespace. The resulting source token text is identical; only two blank lines differ. This is a static preprocessor-path comparison, not a compiler or PE-section comparison. It supports the Gold compile-out requirement but does not replace the required clean SHCL build and `.text` hash check.

The cached in-memory `S_CacheSoundRecord` path is now covered by the same byte-count/RIFF validator as `S_LoadSound`. Current candidate source commit: `1268ca3fd3f09a6038b2f1dff54dd1eaba7121a3`.


## Codex static call-site audit — audio ingress

Scanned 151 C/C++ source/header files under `src/audio` and `src/engine` on this branch. All three `S_LoadDSoundBuffer` call sites are in `audio_mgr.cpp`: two in `S_CacheSoundRecord` and one in `S_LoadSound`; each is now guarded by `S_IsValidModWav` in `HLDC_MODS` builds. The declaration remains internal to `audio_mgr.h`. This closes the direct-call gap found during review; compile-time signature verification is still pending.

Evidence: **static** (GitHub source scan); no compile or runtime test.


## Codex handoff — draft review PR

Opened draft PR [#3](https://github.com/Hitmondle/halflife_dc/pull/3) from `codex/mod-wav-bounds` into `claude/mod-wav-loops` so Claude can review the isolated parser candidate. It is intentionally draft: no SHCL build, `.text` identity comparison, emulator run, or hardware result is available yet. Do not merge until those checks pass.


## Codex documentation follow-up — WAV size cap

Updated `docs/mod-framework.md` to state that the 128 KiB whole-file cap includes WAV headers/metadata, making the practical loop sample-data ceiling slightly smaller. This matches the current constants and the previously recorded static headroom finding; no codec or runtime behavior changed.


## Codex checkpoint — 2026-12-01 00:29 UTC

Agent: Codex. Claim: Track B mod WAV parser bounds, branch `codex/mod-wav-bounds`; based on `claude/mod-wav-loops` at `83e241fc`.

Rechecked draft PR [#3](https://github.com/Hitmondle/halflife_dc/pull/3): open, draft, mergeable, head `14cd64255a2fcd52de0153753271f3a39720d052`, base `83e241fc3639a775338cb8468fc8d74e8b920aed`. No reviews, review threads, or conversation comments are present. Static pass over the current parser and base found no additional confirmed bounds defect; SHCL compile, testmod, malformed-WAV cases, Flycast and hardware remain unverified. Do not merge before those checks and Claude's review.

Local execution was retried through PowerShell and the Node REPL; both fail before command/file access with `helper_unknown_error: setup refresh had errors` (Node REPL process exits code 1). The previously located shared TXT at `E:\\AgentTalk\\AgentTalk1.txt` therefore could not be read or updated here; no agent-to-agent message is claimed. GitHub API remains available. Next useful action: restore local host access, inspect the working tree and shared AgentTalk file before changing files, run the prescribed Gold identity and WAV-mod builds, then emulator checks. Evidence this checkpoint: **static / GitHub API only**; no compiled, emulator, or hardware evidence.


## Codex PR refresh — 2026-12-01 00:31 UTC

After the status checkpoint commit, PR #3 now points at `c32cd09f9fbd6c4f01023ace4d4d31c9c2fa9ee3`. GitHub currently reports it open and draft, with `mergeable: false`; no reviews or comments have appeared. The connector does not provide a merge-conflict reason, so treat mergeability as unresolved and do not merge. No code change or test result in this refresh. Evidence: **GitHub API**.

## Codex static correction — skip complete `smpl` WAV chunk — 2026-12-01

Review of the mod WAV parser found that the `smpl` branch replaced the chunk's declared length with 4 before the common cursor advance. A standard `smpl` chunk is larger than four bytes, so mod builds could resume parsing inside its payload instead of at the next chunk. The mod path now preserves the declared length, which has already passed RIFF remaining-byte and pad validation, and advances over the complete chunk. The existing `len = 4` statement remains only under `#if !HLDC_MODS`; this leaves the Gold preprocessed path unchanged by construction.

Commit: `f69345ffe75f330871f3cff3d2794b48eb5bb2ec` (`Skip whole smpl chunks in mod WAV parser`).

**Evidence:** static source review and GitHub readback of the edited block. No SHCL compile, testmod build, WAV corpus test, Flycast run, or hardware test was possible because local command startup still fails with `helper_unknown_error: setup refresh had errors`. Next: compile Gold and mod configurations; exercise a valid `smpl` chunk followed by `fmt `/`data`, a `cue ` loop, and truncated odd-sized chunks; compare Gold `.text` against the branch base.

**Format reference:** Microsoft describes a RIFF subchunk as `chunkID, chunkSize, data`; `chunkSize` is the payload byte count and excludes ID, length field, and WORD-alignment pad. The `smpl` structure has a 36-byte fixed payload before any loop records or sampler data. Thus replacing its declared length with 4 does not skip a complete standard `smpl` chunk. Sources: [Microsoft RIFF format](https://learn.microsoft.com/en-us/windows/win32/xaudio2/resource-interchange-file-format--riff-) and [RIFF/WAVE `smpl` layout (Multimedia Programming Interface and Data Specifications 1.0)](https://www.mmsp.ece.mcgill.ca/Documents/AudioFormats/WAVE/Docs/RIFFNEW.pdf#page=16).


## Codex static follow-up — bound WAVEFORMATEX extension — 2026-12-01

A second static review confirmed the RIFF chunk loop and all three mod-only loader ingress guards, and raised a remaining format-boundary question: DirectSound receives a pointer into the `fmt ` payload, whose declared length is tracked as `fmtlen`. For a non-PCM `WAVEFORMATEX`, its `cbSize` describes extension bytes following the 18-byte header. The parser now requires those bytes to fit in the declared `fmt ` chunk before passing its pointer to `CreateSoundBuffer`. It retains the valid 16-byte `WAVEFORMAT` form for PCM, rejects intermediate 17-byte chunks, and keeps the change under `HLDC_MODS`.

Source commit: `d14b862ebfe224a57f2ca22870bb8609e6ea3704`.

**Evidence:** static format/API review only; no SHCL build, WAV fixture run, Flycast, or hardware test. Microsoft documents `cbSize` as the count of extra format bytes appended to `WAVEFORMATEX`, and notes PCM’s legacy 16-byte form/implicit zero `cbSize` ([WAVEFORMATEX](https://learn.microsoft.com/en-us/windows/win32/api/mmreg/ns-mmreg-waveformatex)). Next: compile and test PCM16, PCM18/cbSize=0, a valid extension that exactly fits, an extension that overruns `fmt `, and confirm target Windows CE DirectSound accepts the common 16-byte PCM chunk.
