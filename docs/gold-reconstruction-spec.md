# Gold 2001 reconstruction + mod framework — requirements digest

Condensed from the owner's full brief (2026-11-29). Section numbers match the brief.

## 1–3 Mission, priorities, historical scope
- Primary: June 2001 gold master from the May 15 2001 prototype. Fix low/uneven FPS, drops, long loads.
  Online multiplayer out of scope; keep restored MP code intact but disabled.
- Secondary: isolated, Dreamcast-native GoldSrc mod-porting framework (WON-era first, then later GoldSrc,
  then optional Xash-style extended limits). Must not affect Gold 2001.
- Priority order: correctness > retail HW compatibility > preserve content/presentation > FPS > pacing >
  loads > memory/stability > authenticity > mod framework > maintainability > usage efficiency.
- Modern tools allowed for analysis/build/test. Runtime technique must have been possible in 2001.
- Keep WinCE, original D3D renderer approach, VC6 + Dragon SDK. Never present the result as a recovered
  historical master.

## 4 Baseline
- May 15 prototype only. Never use, fetch, or compare the May 23 scene release.
- Keep the prototype unchanged; separate dirs for generated output.

## 5 Preservation (absolute)
All maps, geometry, textures (res, mips, filtering), models/polys, animation, lighting, effects, particles,
decals, blending, colours, NPCs, scripts, AI, collision, physics, weapons, movement, difficulty, audio,
menus, HUD, loading screens, controls, display modes, regions, VMU, saves (where possible).
Asset payloads byte-identical where possible; lossless repackaging allowed with proof.
**Forbidden shortcuts:** lower res/texture/filtering/polys/LOD/draw distance, remove lighting/effects,
fewer particles/NPCs, lower AI rate, simpler physics/animation/audio, altered game speed, merging levels,
modern enhancements, frame skipping, overclock, extra RAM, Xash3D engine, KallistiOS.

## 6 Target
Retail Dreamcast: SH7091 200 MHz, PVR2 CLX2, 16 MiB RAM (minus WinCE), 8 MiB VRAM, 2 MiB AICA, GD drive.
Toolchain: VC6 + WinCE SDK 2.1 for Dreamcast. MS SH-4 ABI and asm syntax; verify ABI independently.

## 7 Git
Fork maximqaxd/halflife_dc (reuse if exists), `upstream` remote, immutable baseline tag, branches
`gold-2001` and `mod-framework`. Routine reversible ops authorised. No force-push, no upstream PRs without
approval. Check licences; never push prototype data, proprietary assets/SDK, GDI/CDI, secrets, big binaries.

## 8 Baseline establishment
Identify revision; inspect build; locate prototype; asset manifest + hashes; build unmodified; baseline GDI
(+ CDI); verify boot; benchmarks. Classify differences (original bug / RE error / compiler / build / mastering
/ emulator). Review `HLDC_FIXES` sites individually. Keep an original-behaviour reference build.

## 9–10 Research
Historical (Captivation, Gearbox, Sierra, Valve; contemporary reviews). Comparable DC titles (verify SDK/API).
Community refs (KOS, DreamHAL, SH4ZAM, GTA/N64 ports, Quake ports) — read source, not READMEs.
**Mandatory:** Kalisto, "Optimizing Dreamcast Microsoft Direct3D Performance" (Mar 1999) — full audit:
object/group culling, fewer DrawPrimitive calls & state changes, strips / indexed, vertex type choice
(D3DVERTEX vs LVERTEX vs TLVERTEX, benchmark both), 32-byte vertex alignment, D3DDP_DONOTCLIP only when
provably inside near plane, precomputed primitive layout, data locality, WinCE perf viewer.
Keep a technique register (bottleneck, mechanism, already used?, SDK has it?, compatible?, 2001-feasible?,
correct?, benefit/cost, verification).

## 11–34 Engineering areas (measure first; Pareto)
- 11 Profiling: CPU/GPU/cache/bandwidth/disc/alloc/sync/pacing bound? Instrumentation removable.
  Target stable 30 fps, no artificial cap; understand cap vs physics before changing it.
- 12–13 SH-4 codegen: globals→locals, spills, inlining, struct copies, compiler flags (no unsafe FP),
  division strength reduction (signed-correct), reciprocals only where numerically safe, avoid double promotion.
- 14–15 FPU: FIPR (pipelined), FTRV/XMTRX (batching; frustum planes as matrix), FSRRA (error-bounded),
  FSCA (verify angle encoding), FSQRT, FMAC (rounding), paired FMOV. Preserve FPSCR/FPUL/XMTRX/banks/ABI.
  SH4ZAM = reference only; reimplement period-compatible kernels.
- 16–20 Memory: 16K D$/8K I$, 32-byte lines, direct-mapped conflicts, alignment (unaligned faults),
  hot/cold layout; PREF / MOVCA.L / OCBWB / OCBI / OCBP carefully; OCRAM low priority; SDRAM row/bank
  hypotheses; store queues / DMA only via WinCE-supported paths; memcpy/memset fast paths by real size mix.
- 21–24 Rendering: TBDR-aware state/batch/submission; preserve multipass/blend order; T&L loops blocked
  (~32 verts as start), FIPR/FTRV; BSP/PVS conservative culling, reuse PVS; studio models: cache bone
  matrices, avoid repeated decompression; never lower animation rate.
- 25 Textures/VRAM: residency, redundant uploads, dedupe only true equivalents, strict VRAM budget.
- 26–28 Loading: trace file opens/reads/LBAs for boot, new game, transitions (HL + Blue Shift), saves,
  texture swaps; disc ordering by measured access; read aggregation; bounded read-ahead/async; reuse resources
  between maps; zlib hot loop; evaluate size vs decode time; asset tools (studiomdl/qlumpy/makels).
- 29–33 Memory mgmt, general engine (keep iteration and RNG order), frame pacing (no tearing, PAL/NTSC),
  WinCE overhead, audio (no quality loss).
- 34 Release fixes: crashes, corruption, alignment, leaks, saves; separate from perf commits.

## 35–48 Mod framework (after Gold 2001 base is stable)
- Compile-time isolation (`HLDC_MODS`, optional `HLDC_EXTENDED_LIMITS`/`HLDC_XASH_COMPAT`); zero cost in Gold 2001
  (no extra allocations, arrays, lookups, startup, menus). Shared core improvements, not a divergent fork.
- Static-link architecture: per-mod executable/disc built from source; x86 DLLs never run. Native SH-4 module
  loading only if proven safe. Closed-source mods unsupported.
- Tiers: 1 content-only/HL-code mods; 2 WON-era SDK mods; 3 later GoldSrc; 4 Xash-style extended limits.
- Research sources: Valve halflife SDK, hlsdk-versions, half-life1_win32_722, xash3d-fwgs, xash3d,
  hlsdk-portable, halflife-unified-sdk, halflife-updated. Respect licences (no GPL into the reconstruction).
- Interfaces: GiveFnptrsToDll, GetEntityAPI(2), GetNewDLLFunctions, client callbacks — real semantics,
  no silent no-op stubs; unsupported → explicit error.
- Scripting: command buffer (exec, alias, bind, wait, +/-), cvars, cfg order, entity scripting
  (scripted_sequence, multi_manager, …), model events, `.sc` events, sentences/titles, liblist.gam (+gameinfo.txt extended).
- Entity registration generated from LINK_ENTITY_TO_CLASS. Mod-aware FS with search paths; read-only disc; VMU persistence.
- Asset conversion pipeline (BSP, WAD→PVR, MDL→Neo, sprites, audio) reporting any loss explicitly.
- Compatibility analyser (host-side, machine-readable report, classification categories).
- Demo: original/licensed test mod incl. one custom SH-4-compiled entity. Prove non-interference with Gold 2001.

## 49–54 Test, mastering, release
- Benchmarks across both campaigns: avg/median/p95/p99 frame time, spikes, CPU/GPU split, draw calls,
  cold/warm load, reads/seeks, decompression, allocations, peak RAM/VRAM, audio errors.
- Flycast for functional/provisional; physical HW for final. Classify evidence level. Never claim untested results.
- Regression: differential numeric tests, ABI checks, screenshots, saves, transitions, long sessions, parsers.
- Acceptance: real bottleneck, compatible, preserves behaviour, complete, verified, meaningful gain, acceptable cost.
- Discs: GDI (GD-ROM layout) and self-boot MIL-CD CDI (WinCE boot chain: IP.BIN, 0WINCEOS.BIN, HALFLIFE_DC.EXE;
  check capacity; no overburn; lossless only). Same for mods, separate images. Local only.
- Build automation with configurable paths, profiles Gold2001 / Gold2001Profile / ModFrameworkWON / ModFrameworkExtended.

## 55–56 Workflow & efficiency
Phases A foundation → B research/profiling → C perf implementation → D integration/candidate → E mod
foundation → F extended → G validation/mastering. Concise docs, targeted reads, logs kept local,
subagents only for cheap focused tasks, update `docs/status.md` at checkpoints.

## 58–60 Deliverables & completion
See brief sections 58–59; governing test: "Could a Captivation/Gearbox engineer have shipped this in June 2001,
and does it make the same work run faster on retail hardware?" Do not make Half-Life do less.
