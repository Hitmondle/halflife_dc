# PC mod compatibility (WON / Steam GoldSrc mods)

How it works: the Dreamcast engine already loads PC-format maps (BSP v30), studio models (v10) and 8-bit
WAD3/embedded textures. A PC mod folder is copied to the disc as-is (binaries skipped), any WAD/model/
sprite/sound its maps reference that the Dreamcast disc lacks is taken from your PC `valve` folder
(loose or inside `pak0.pak`), and the mod appears on the Dreamcast **Mods** menu.

What cannot be copied is **game code**: PC mods ship x86 DLLs, the Dreamcast is SH-4. A mod that only uses
Half-Life's own game code works now. A mod with its own code needs that code compiled for SH-4 from source.

Evidence: **E** = booted and played in Flycast, **B** = disc builds, **-** = not tried.

| Mod | Game code | Status | Evidence | What's needed |
|---|---|---|---|---|
| USS Darkstar | Half-Life's | **Works** | E: `dsintro` loads and renders (before sky conversion) | boot check of the converted sky |
| Half-Life: Uplink | Half-Life's | Builds; textures from `hldemo.wad`, `sample.wad` missing on this PC | B | the two WADs (from an Uplink install) |
| Poke646 | custom | Maps load, custom weapons/monsters missing | B | port `hlsdk-portable/poke646` |
| Afraid of Monsters / DC | custom | as above | - | port `hlsdk-portable/aom`, `aomdc`; AoMDC is 609 MB, disc space tight |
| They Hunger | custom (`einar.dll`) | as above | - | port `hlsdk-portable/theyhunger` |
| Opposing Force | custom (`opfor.dll`) | **port in progress** (`mods/gearbox`): merged, client nearly compiles, server not yet | - | SDK 2.x structures in the DC game code (see below) |
| Azure Sheep | custom | as above (not installed here) | - | port `hlsdk-portable/asheep` |
| Deathmatch Classic | custom, multiplayer | not playable | - | port `hlsdk-portable/dmc` + multiplayer (`HLDC_MP`) + bots |
| Ricochet | custom, multiplayer | not playable | - | Valve source + multiplayer + bots |
| Team Fortress Classic | closed | **not possible** | - | no source exists |
| Counter-Strike 1.5 / 1.6 | closed | **not possible** | - | no compatibly licensed source (ReGameDLL is GPL, incompatible with the Valve SDK licence) |

## Porting a custom-code mod (next work)
hlsdk-portable branches are SDK reimplementations under Valve's SDK licence (same as this project).
A port = take the branch's changes against hlsdk-portable `master`, apply them to this repo's SDK-1.0-era game
code in `mods/<name>/dlls` (same file name replaces the SDK file), build with `--mod`. One code mod per disc
(static link). Expect real work per mod: newer SDK code, weapon prediction, client HUD changes.

### Tooling (done)
- `python -I tools\port_hlsdk_mod.py <hlsdk-portable clone> <branch> <name> [--force]` writes `mods/<name>`:
  3-way merge of every changed dlls/cl_dll file onto the DC code, new files copied, pm_shared headers,
  conflicts auto-resolved to the mod side except DC-specific code (save/restore registration, HLDC_, Mnemo),
  classes moved to headers keep their SR_FRIEND lines, include guards repaired. Hand fixes live in
  `tools/ports/<name>.patch` and are re-applied on every run.
- Mod builds compile the game from a merged tree (SDK + mod files) with `#pragma once` on guard-less SDK
  headers and `tools/hlsdk_compat.h` force-included. Dropping `D:\Half-Life\gearbox` into the launcher picks
  up `mods/gearbox` code automatically.

### Opposing Force: where it stands (2026-11-29)
`opfor` @ 7d618678: 65 files merged, 72 added, 0 conflicts left. Build: client 2 files failing, server ~100.
The remaining errors are one gap: the DC game code is the 1998 SDK 1.0 layout; OpFor is written against
SDK 2.x, which declares every weapon class in `weapons.h` (OpFor's spore launcher derives from `CShotgun`),
has the status bar (`SBAR_*`), observer support and HUD title fields. Next: bring those SDK 2.x declarations
into `mods/gearbox` (patch), then save/restore registrations for OpFor's EXPORT functions, then boot `of0a0`.

### Opposing Force: route decided (2026-11-29, `tools/engine_gap.py hlsdk-portable opfor`)
Splicing SDK 2.x pieces into the SDK 1.0 DC code snowballs, so OpFor will use hlsdk-portable's complete
`opfor` server code on top of a Dreamcast glue layer (mod builds only). Measured gap:
- **Events:** the DC engine has no client event system (PC 1.1+ feature). 29 events, 74 call sites
  (all weapons, train, vehicle) -> server-side event layer producing the same sound/anim/flash/brass.
- **entvars_t:** DC layout is older (82 fields vs 123, different order). 19 SDK 2.x fields used
  (endpos startpos impacttime starttime playerclass maxspeed fov weaponanim pushmsec bInDuck flTimeStepSound
  flSwimTime flDuckTime oldbuttons groupinfo iuser1-3 fuser1) -> appended in mod builds.
- **Engine calls:** game code calls PF_* directly on DC; SDK 2.x uses `g_engfuncs` (21 direct uses + macros)
  -> table generated from both enginecallback.h files. 6 macros the DC engine lacks: PLAYBACK_EVENT_FULL,
  PRECACHE_EVENT (event layer), GETPLAYERAUTHID ("LOOPBACK" in single player), SET_PAS/SET_PVS/
  CHECK_VISIBILITY (only in network code the DC engine does not call).
- Entry points: all 32 the DC engine calls exist with the same names in SDK 2.x.
- Save/restore: generate the function registry from every EXPORT member function.

Boundary check (`tools/abi_diff.py`): only `entvars_t` and `edict_t` really differ between DC and SDK 2.x;
globalvars_t, KeyValueData, cvar_t, SAVERESTOREDATA differ only in const/spacing; TraceResult and ENTITYTABLE
are identical. `edict_t` has the same field *names* in a different order, and game code only uses names.
Rule for the glue: **engine<->game types come from the DC engine headers (searched first), everything else
from SDK 2.x.**

Progress:
1. [x] SDK 2.x entvars_t fields appended in `src/engine/progdefs.h` under `HLDC_MODS` (Gold byte-identical;
   Darkstar still runs; ~196 bytes more per edict in mod builds).
2. [ ] full-tree build mode: hlsdk-portable `dlls/` as the server, DC headers first.
3. [ ] `g_engfuncs` table generated from the two enginecallback.h files; GETPLAYERAUTHID; PVS/PAS helpers.
4. [ ] server-side event layer for the 29 events.
5. [ ] generated entity table and save/restore registry for the whole tree.
6. [ ] boot `of0a0`, then fix runtime issues (memory first).

## Known gaps
- HUD text from `game_text` / `UTIL_HudMessage` does not show (client receives it; under investigation).
- Mod skies: the mod's `gfx/env/*.tga` faces are converted at staging by `tools/sky_pvr.py` to the prototype's sky format (512x512 RGB565 VQ PVR; lossy like the prototype's own skies; `--check` compares quality). Skies inside a mod `.pak` still fall back to desert. Not yet boot-tested. Mod menu art (`gfx/shell`) is not used — mods appear on the
  Dreamcast-style Mods page instead.
- RAM/VRAM: large PC maps may exceed 16 MB RAM / 8 MB VRAM; not yet measured.
