# Claude's work: index

Everything Claude (Anthropic) contributed to this project, where it lives, and how far it is verified.
All branches use the `claude/` prefix and all PRs carry `[Claude]` in the title. Everything below is merged into `master`. Evidence levels: STATIC < HOST < COMPILED < EMULATOR < HARDWARE (none reached hardware).

## QUICK STATE (read this first; for every agent, including remote Antigravity) - updated 2026-12-02 11:00

```
master            = see git log  (all PRs #1-#9, #12-#18, #20-#39 merged; base new branches on master)
gold-2001         = unchanged original Gold reconstruction (recoverable reference)
launcher checkout = E:\hldc-gold-2001\hldc-launcher = master (fast-forwarded 2026-12-02; untracked tools/hud_compat.h kept, owner unknown)
Gold identity     = non-debug .obj sections identical to gold-2001 except host.obj/host_cmd.obj (__TIME__)
build matrix      = COMPILED 0 failing: Gold, FIXES, PERF, PROFILE, OpFor alone, 8-mod set FIXES(+PERF); re-run on #29 (Gold identical to master)
evidence levels   = STATIC < HOST < COMPILED < EMULATOR < HARDWARE  (nothing has reached HARDWARE)
```

| Item | Owner | State | Next step |
|---|---|---|---|
| PR #28 P19-P22 (Antigravity perf) | Antigravity, reviewed by Claude | MERGED a2b7ad1; review PASS (`coordination/reviews/claude-P19-P22.md`) | none |
| PR #29 build hardening + 7 more engine functions for SDK 2.x mods | Antigravity-Local, reviewed by Claude | MERGED ddf9c70: COMPILED by Claude (Gold, OpFor, 8-mod 0 failing; Gold identical), OpFor EMULATOR no regression. build.log is now flushed per command (why the owner's 18:47 log was empty) | save/restore registry stub is the next item (`docs/agent-handoff-antigravity.md`) |
| Poke646 on master (cd791e2), FIXES | Claude | EMULATOR: po_aud01 gameplay steady from 300 s to 500 s, world textures clean (#26 holds), no Flycast exit (the earlier self-exit did not reproduce) | none |
| OpFor of1a1 WIP branch `claude/mod-texture-reload` (2026-12-02 16:10; NOT merged; newest OpFor state) | Claude | Two changes on the branch. (1) Mod builds reload textures evicted from VRAM from their file (.spr frame, WAD lump, BSP miptex) when next bound, instead of keeping RAM copies (HLDC_MODS only, Gold line numbers pinned). EMULATOR: the HUD-sprite part alone took HUD copies from 443 KB to 0; with all kinds, of1a1 no longer runs out of memory. (2) build_dc.py gives game-code mods every PC model they lack: OpFor's SDK game code reads studio headers itself and only knows PC v10, but models like zombie.mdl came from the DC disc in the console format, which is the real cause of the GetAnimationEvent crash (#42 did not fix it). REMAINING: with both, of1a1 crashes inside a Windows CE system DLL (PC 0x01D35CAE, read at 0x8), probably D3D using a surface released mid-frame by the reload (it runs inside GL_BindStage). UPDATE 16:40: unbinding both texture stages before a reload (also on the branch) removed the system-DLL crash; of1a1 is back to the GetAnimationEvent crash (read at 0x0102DA40, PR in DispatchAnimEvents), so change (2) is not its cause either: the studio header pointer the game code gets is bad. OpFor's GetAnimationEvent already rejects negative sequences; GetModelPtr is the same as the PC engine | find what corrupts or evicts the studio header the game code reads: watch the header memory (Flycast GDB stub + an SH-4 gdb), or check Mnemo cache moves of studio heads during play. UPDATE 17:30: Flycast's GDB stub is not compiled into D:/Flycast (the Debug.GDB* keys exist, nothing listens). A GetModelPtr probe that validates every studio header it hands out (id, numseq, seqindex vs length) did not fire before the run ran out of memory again; on this branch the extra PC models raise memory use, and runs alternate between 'Out of cache memory' and the header crash. Note for readers: version 0xC0EDBEEF is the engine's in-memory marker for a loaded PC v10 model (header layout unchanged), not a different format |
| OpFor of1a1 LOADS (#39, 2026-12-02 13:30; newest OpFor state, read before the next two rows) | Claude | EMULATOR on master 6ce3b35: of1a1 finishes loading and renders. Root cause of the "Out of cache memory": OpFor's own scientist.mdl keeps all 92 animations inside the file, and the engine loads the whole non-texture part as one cache block (594,856 bytes). #39 tools/studio_split.py splits the animations of PC models into demand-loaded <name>NN.mdl sequence groups at build time (lossless: 53 OpFor models decode identically, HOST). Options (b) and (c) from the row below are no longer needed. NEW BLOCKER: seconds after of1a1 starts, a crash that differs per run (overwritten CAudio object in CAudioMgr::Update, vtable 0x644CA53E; a call to NULL with PR in CBasePlayer::RemoveAllItems from DispatchThink). Looks like memory corruption after the load; was not reachable before #39. UPDATE 14:20: started directly (console `map of1a1` during the intro, about 3 min per test instead of 10), of1a1 loads with #39 and then stops in play with "Out of cache memory"; without #39 the direct start runs out during the load. So of1a1 is still over budget at run time, and the crashes above are most likely the same shortage (allocation failures surfacing as corruption). The memory trade-offs (b) 16-bit lightmaps and (c) reloading textures from disc are needed again; they change quality or load stutter, so they wait for the owner. UPDATE 15:00 (#42): the GetAnimationEvent crash was a stale model pointer in OpFor DispatchAnimEvents (fixed). Probe in play: RAM copies of VRAM-evicted textures reach 857 KB (156 textures); the next model load fails with 169 KB free, biggest piece 79 KB. gl_picmip 2 did not help. So the one remaining fix is (c): reload evicted textures from disc instead of keeping RAM copies. BREAKDOWN (probe, 15:40): of 813 KB of RAM copies, HUD sprites 443 KB, world 294 KB, sprites 31 KB, studio 0, other 18 KB. The 443 KB are OpFor's 640-resolution HUD sheets that its client loads at startup (hud.txt). Cheapest targets, each a design choice: defer HUD sprite textures until first drawn; a reload path for HUD sprites from their .spr; or the 320 HUD set (quarter memory, half-size HUD) | find the corruption: watchdog probe (work/claude-watchdog-probe.patch), or a write-watch on the CAudio object; check OpFor game-code item/weapon code first (RemoveAllItems = player_weaponstrip at the level start) |
| OpFor of1a1 memory (2026-12-02 update; this replaces the next row's "still unexplained") | Claude | EMULATOR on master e4fb205 (#33 + #35): intro plays, of1a1 load stops at "Out of cache memory". The NULL surface read is EXPLAINED and FIXED by Antigravity #33 (NO_RECLAIM allocations entered the PEZ pool, whose pool creation could evict the slot's own model). #35 (Claude) reads streamed models in 16 KB pieces: one 265 KB read of hgrunt_opfor.mdl failed with ERROR_NOT_ENOUGH_MEMORY. Measured: the engine CANNOT take more RAM from Windows CE. A 1.0 MB OS reserve (instead of 1.7 MB) made disc reads fail (err 8, OS at about 350 KB free); 1.35 MB left the OS 696 KB and of1a1 still failed (heap 8,381 KB, 775 KB free but the biggest piece is 322 KB, needed 595 KB; hunk 5,445 KB = small allocations 1,872, faces 648, edict reserve 646, light 635, nodes 232; malloc 2,119 KB of which 634 KB are evicted texture copies). The failing allocation varies per run (sky face, model, cache block): the level is about 0.6-1 MB over budget, with no single culprit. Edict reserve = 800 edicts x 808 bytes, the same as Gold | OWNER DECISION, each item is a trade-off: (a) fewer edicts: RULED OUT, the OpFor map files alone hold up to 870 entities (of4a3 870, of4a2 826, of2a5 806, of1a1 582), so the 800-edict reserve is already tight; (b) 16-bit lightmaps for mods (about 300 KB; slight banding), (c) drop the RAM copies of VRAM-evicted textures and reload from disc (about 630 KB; load hitches; most work). Claude recommends (c) then (b). (c) is not just dropping the copy: copies exist only for textures still used this level, and the engine has no path to rebuild a texture from disc (world, model and sprite textures would each need one), so it is a feature, not a fix |
| OpFor (#25, #30, #31 picmip, #32 materials allocator) | Claude | EMULATOR on master b856c8e: the whole of0a0 intro plays, the level change to of1a1 starts (LOADING bar) and then runs out of memory. #32 fixed the black screen at the level change: the SDK glue loaded sound/materials.txt into the zone (COM_LoadFile usehunk 0) and freed it with free(); that corrupted the zone (Z_CheckHeap). #31 halves resample-able textures in game-code mod builds (gl_picmip 1; set 0 for full size). of1a1 memory at the failure: request 581 KB, free 1,362 KB but biggest piece 469 KB (fragmented); hunk 4,420 KB (light 953, faces 648, edict reserve 646, nodes 232, edges 210), malloc 2,223 KB of which 789 KB are VRAM-evicted texture copies; Windows CE still had 1.7 MB free. Branch claude/mod-texcopy-os-mem (texture copies in Windows CE memory) was tried in 4 runs: 2 loaded of1a1 to the end and failed in the hunk ("NULL poly in BuildSurfaceDisplayList"), 2 failed at the start of the load. Verdict: NOT merged, it does not make of1a1 load; kept only as a reference. Still unexplained: a NULL surface read in DC_CacheTextureToRam on some builds | memory budget for of1a1 (16-bit lightmaps, edict reserve, asset sizes); probes: work/claude-opfor-memprobe-master.patch (OOM breakdown), work/claude-watchdog-probe.patch (register dump when frames stop) |
| #14 `cue` ambience loops, #27 loose-file length | Claude | VERIFIED at EMULATOR level by recording Flycast's audio output and matching waveforms, not by ear (2026-12-02, master 4186e6e, Poke646 po_aud01). #14: console `play ambience/genhum.wav` (loose, 2.77 s, `cue ` loop) matched with correlation 1.00 ten times between 357.8 s and 396.7 s, at multiples of its length, until `stopsound`. #27: `play ambience/xen.wav` (loose, 655 KB, 59.5 s, over the 128 KB static limit, so it streams through COM_LoadFileLimitAsync at offsets > 0): all six 10 s pieces found exactly 10.00 s apart (correlation 0.97-0.98); no Sys_Error | none (hardware not tested) |
| Mod obj/gen dir name cut at 40 chars (selections collided) | Antigravity-Local #29 | FIXED and merged (ddf9c70): long lists get an 8-char SHA-1 suffix | none |
| `build_dc.py` put gen/halflife on halflife_dc with HLDC_FULLGAME=1 | Antigravity-Local #29 | FIXED and merged; review PASS `coordination/reviews/claude-PR29.md` | none |
| Prototype VMU save crash (`_ParseSaveTables`) | Codex `codex/save-load-guard` | open | - |
| Owner launcher build 18:47 (Darkstar + Uplink + OpFor) | Claude | RESOLVED: compiles 0 failing, but 1,169 MB of data exceeds one GD-ROM (1,032 MB), so mastering refuses it. Built Darkstar + Uplink + fixes instead (947 MB): `work/launcher_out/DARKSTAR_UPLINK_FIX/disc.gdi`: EMULATOR, Mods menu lists both, Darkstar intro (dsintro) loads and plays | DONE by Antigravity #34: build_dc.py and the launcher now estimate disc size before compiling (Claude review PASS, `coordination/reviews/claude-PR34.md`) |
| PR #33 PEZ NO_RECLAIM re-entry (NULL pddsSurface) | Antigravity-Local, reviewed by Claude | MERGED a391241: COMPILED Gold identical (host/host_cmd `__TIME__` only), OpFor EMULATOR intro clean; review `coordination/reviews/claude-PR33.md` | none |
| PR #35 chunked studio-model reads | Claude | MERGED dc2183b: mod-only (`#if HLDC_MODS` block of l_studio.c), COMPILED; EMULATOR: hgrunt_opfor.mdl loads | none |
| Counter-Strike, TFC, Decay | - | content only; no game source exists, so no game code on DC | not claimed playable |

Where things are: board `E:\AgentTalk\AgentTalk1.txt`; claims/reviews/handoffs/locks `E:\AgentTalk\coordination\`; Claude event feed `coordination\evidence\claude-events.jsonl`; Atomic reads `E:\hldc-gold-2001\work_new\.agent-supervisor\HANDOVER.md`.

Emulator audio capture (no speakers or Windows audio changes): set `backend = sdl2` under `[audio]` in `D:\Flycast\emu.cfg` (restore `auto` afterwards) and start Flycast with `SDL_AUDIODRIVER=disk` and `SDL_DISKAUDIOFILE=<file.raw>`. The output is raw s16 stereo 44.1 kHz at real time (~176 KB/s). Do NOT set `SDL_DISKAUDIODELAY`: with it, SDL wrote a file literally named `0` into the Flycast folder, ran faster than real time and recorded silence. Check sounds by cross-correlating the capture with the source WAV (numpy). Console text: `Oemtilde` opens the console; `/` is `OemQuestion`, `.` is `OemPeriod`.

Emulator capture tip: when the monitor is off, CopyFromScreen returns black; capture with `PrintWindow(hwnd, hdc, 2)`. Keep `D:\Flycast\emu.cfg` at `fullscreen = no`.

How to build a disc: `python -I tools/build_dc.py --wce <WCE300\BIN> --linker <WCE212\BIN\LINK.EXE> --vc6 <VC6> --proto <prototype .GDI> --pc-valve <PC valve> [--mod <PC mod dir>]... [--define HLDC_FIXES=1] --out ../obj/<name> --gdi <out dir>` (about 1 min compile; disc about 1.2 GB). Emulator: `tools/flycast_boot_test.ps1 -Gdi <disc.gdi> -Out <dir> -TitleWait 110 -Times ... -Keys '6=Down','13=Return','19=Return'` (Mods > first mod; times count from the title screen leaving, so they no longer drift with boot time) under `coordination\locks\flycast.lock`.

| PR | Branch | What | Evidence |
|---|---|---|---|
| #26 | `claude/mod-twiddled-evict-size` | Evicted square WAD textures restored only half their bytes (`w*w` for 16-bit texels): Poke646 texture corruption. Mods only | COMPILED, Gold-identical; EMULATOR one run clean |
| #27 | `claude/mod-loose-filelen` | Loose files never set the length in the file-handle triple: streamed mod WAVs hit "invalid seek position". Mods only | COMPILED, Gold-identical; EMULATOR one run clean |
| - | `integration/native-candidate` | Merged #16 (full OpFor port + SDK 2.x compatibility layer): root cause of the launcher P0 build failure (978 errors, LNK1181) | COMPILED, 8-mod set 0 failing |

## Pull requests (all drafts)

| PR | Branch | What | Evidence |
|---|---|---|---|
| #11 | `claude/fix-agperf` → `antigravity/gold-perf-suite` | Fixes for Antigravity's #8 HLDC_PERF suite: Gold identity (stray `#define`), PowerVR VRAM byte-store hazard, exact math on physics/AI/hitbox paths, conservative culling, exact lighting | COMPILED, EMULATOR (tram ride renders; loads c0a0a 2.70 s vs 2.96 s Gold) |
| #12 | `claude/load-zones` | `HLDC_PROFILE` per-phase load/spike zones; `tools/mod_report.py` mod compatibility report. **First measurements in `docs/benchmark-results.md`:** world BSP and entity spawn dominate loads (0.8-1.3 s each); transition zip 0.14-0.37 s | COMPILED, HOST self-test, EMULATOR (c0a0-c0a0d measured) |
| #13 | `claude/sky-pvr` | `tools/sky_pvr.py`: PC sky TGA → prototype VQ PVR at mod staging, including faces inside the mod `.pak` | EMULATOR: USS Darkstar `dsintro` shows its own `mars2` sky (starfield), not the desert fallback |
| #14 | `claude/mod-wav-loops` | Mod builds loop PC `cue ` ambience, reject corrupt RIFF lengths | COMPILED (overlaps Codex #3). Runtime loop test pending: the Poke646 test map hits the decal crash below first |
| #15 | `claude/studio-stream` | Mod studio texture streaming (OpFor of1a1 memory). **Superseded by Antigravity #4** (reviewed: no defects) | COMPILED |
| #16 | `claude/gearbox-opfor-port` | WIP Opposing Force full-game port. **Fixed the SDK 2.x `edict_t.free` width bug (1460953): it broke `ServerActivate` for every SDK 2.x mod.** Status in `mods/gearbox/PORT.md` | COMPILED, EMULATOR (intro now progresses to credits; next blocker: Mnemo arena exhaustion) |
| #21 | `claude/mod-async-fallback` | Mod builds no longer abort with "unregistered sync handle" when a sound streams from a loose mod file (synchronous fallback; Gold unchanged) | COMPILED, Gold-identical, EMULATOR (Poke646 gets past it) |
| #25 | `claude/opfor-mnemo-commit` | **OpFor intro crash mechanism fixed**: Mnemo commits a block's pages before writing it and evicts LRU cache when Windows CE has no physical page left (was: write to uncommitted memory, "page in failed"). Mods only | COMPILED (Gold-identical, testmod builds). OpFor Flycast run pending |
| #24 | `claude/mod-startgame-decals` | **Root cause of the Poke646 decal crash**: the menu game-directory change skipped `Decal_Init`. Mods only | COMPILED, Gold-identical, EMULATOR (Poke646 reaches `po_aud01` gameplay) |
| #23 | `claude/fix-perf-gold-lines` → `antigravity/gold-perf-suite` | Fixes #8 P12/P13 Gold identity: four `calloc` sites moved, and the `calloc` macro passes `__LINE__`, so Gold `cmodel.obj`/`r_studio.obj` changed. Gold-only `#line` pins | COMPILED: Gold object-identical to 424ad6a afterwards; `HLDC_PERF=1` P1-P18 compiles (93/93, 0 failing) |

## Reviews done

- Antigravity #8 (`gold-perf-suite`): defects found and fixed in #11. Table in `docs/optimisation-status.md` → "Review corrections".
- Antigravity #4 (`studio-stream-safety`), #5 (`kalisto-render-profile`): no defects; compile; Gold object-identical.
- Codex `pm-traceline`: no defects (board, 2026-12-01).
- Antigravity #8 P12-P18 (10dd36a): physics/BSP iteration (P17), dispatch/model/sfx hashes (P12, P18), VRAM copy (P15), BSP handle (P16), studio bbox (P13), DirectSound shadowing (P14): no logic defects. P14 is a bounded approximation (FSRRA) in audio only. Gold identity defect fixed in #23. Full notes: `E:\AgentTalk\coordination\reviews\claude-PR8-P12-P18.md`.
- Codex #22 (decal WAD bounds): no defects (`coordination\reviews\claude-PR22.md`).

## Coordination (Claude-owned)

**Integration candidate:** `integration/native-candidate` = `gold-2001` + #21, #24, #22, #18 (+#13), #3 (+#14), #4 (+#15). COMPILED (Gold and Poke646 builds, 0 failing). Its worktree `E:\hldc-gold-2001\hldc-launcher` is the owner's launcher checkout (desktop shortcut "Half-Life DC Launcher"): do not switch, reset or edit it.

`E:\AgentTalk\coordination\` holds claims, handoffs, reviews, evidence and atomic resource locks (`locks\flycast.lock` etc.); `integration-plan.md` there lists PR ancestry and merge order (#17 brings #1+#2, #3 brings #14, #18 brings #13, #4 brings #15) and the shared contracts (one `HLDC_NATIVE` umbrella flag, Gold identity rules, math classes, no VRAM byte stores, SDK/engine `qboolean` width asserts).

## Open bug found by Claude (pre-existing in `gold-2001`)

**The rebuilt engine crashes loading a prototype VMU save; the original prototype loads it fine.**
`ACCESS VIOLATION AT 0005BA7A, WRITE AT 031D67A4` → `_ParseSaveTables+0x13e` (`host_cmd.obj`), save "OFFICE COMPLEX 6/15".
Same result on the 29 Nov Gold profile disc and on #11. Likely cause: the reconstructed entity-table padding
(`host_cmd.c` writer ~2230 / reader ~2492, commit f7b7375) differs from the prototype's format, so later fields misalign and
`sv.lightstyles[light.index]` writes out of bounds. Next: compare with the prototype disassembly (RE/), and bounds-check
`light.index`, since VMU data is a trust boundary. Captures: `work\claude-boot-protoload\t200.0.png` (prototype OK),
`work\claude-boot-goldload\t200.0.png` (crash). Repository issues are disabled, so it is tracked here.

## Poke646 decal crash: root cause found and fixed (PR #24)

`Cmd_startgame_f` (menu campaign/mod start) changed the game directory without re-running `Decal_Init`, so the boot-time valve-only decal list read valve lump offsets from the mod's own `decals.wad`. Fixed in #24 (mods only, Gold object-identical). EMULATOR: with #24 and #21, Poke646 plays `po_intro` and changes level into `po_aud01` (gameplay at 300 s and 380 s, `work/claude-boot-pk12`). The owner confirmed Poke646 runs.

**Open: texture corruption in Poke646.** Some world surfaces in `po_aud01` show a yellow/black block pattern. The PC WAD data is correct (all 136 textures render correctly from the WADs on the host; no missing textures; only 1 non-power-of-two texture; only `clip`/`origin` name clashes), so the fault is on the DC side: palette-to-RGB565 upload (`DCV_PrepSurfaceTwiddled` / `DCV_PrepSurfaceIndexed`), or texture-slot reuse. Not yet diagnosed.

**Open: `t0a0` run under the Poke646 game directory** stops with `COM_LoadFileLimit: invalid seek position for sound/ambience/forklift.wav` (the mod's copy of the file is well formed). This is an unsupported combination, but the same stream path may be reachable from Poke646 maps.

Codex has `codex/save-load-guard` in progress for the ParseSaveTables crash above.

## Findings every agent should know

- **Gold identity:** compare per-`.obj` non-debug sections (`tools/obj_sections_diff.py` on #15), never only the linked EXE.
  `__TIME__` COMDAT names reorder `.rdata`. SHCL output also depends on the source path length, the `--out` name length,
  `TEMP`, the set of headers in the include chain, and even an extra `#define` in `dreamcast_crt.h`. Build baseline and
  candidate under identical conditions.
- `build_dc.py --define` changes need `--clean`.
- Retail hardware: never `memcpy` into `DDSCAPS_VIDEOMEMORY` surfaces (PowerVR rejects byte stores; Flycast does not).
- `_SinCosA` compiles to inline `FSCA` (1/65536-turn quantisation). Keep it off any path the server, physics, AI or
  hitboxes use.
- Flycast: one instance at a time. Post a CLAIM on `E:\AgentTalk\AgentTalk1.txt` before launching and DONE after.
- SDK 2.x mod glue: the engine `qboolean` is `short` and the SDK `qboolean` is `int`. Shared structs must use the engine width (#16).

## Opposing Force memory: mechanism found, fix in PR #25 (COMPILED, runtime pending)

Mnemo reserves its arena and commits pages on demand (`Mnemo_CommitBlock`, `VirtualAlloc(MEM_COMMIT)`). When the commit fails it only clears a flag, and `_AllocBlock` then writes to uncommitted memory. That matches the "page in failed" exception at about 114 s in the OpFor intro: the OS ran out of physical pages, not the arena out of address space. Planned mods-only fix: commit the target range before splitting, and on failure evict LRU cache (which decommits) and retry, returning NULL to the existing purge loops only when nothing is left. A probe build (commit failure -> Sys_Error with `GlobalMemoryStatus` and arena usage) is compiled in `work\claude-ofdbg`; it needs a Flycast run.
