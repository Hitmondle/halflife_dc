# Mod framework (HLDC_MODS)

Builds a **separate** executable and disc for a GoldSrc mod on the same engine. The Gold 2001 build
compiles none of it: with `HLDC_MODS=0` its code is byte-identical to the unmodified source (checked with
`dumpbin /rawdata` against a reference build).

PC mod folders (with `liblist.gam`) can also be passed straight to `--mod` or dropped into the launcher;
several can share one disc and are started from the in-game **Mods** menu. Status per mod:
`docs/mod-compatibility.md`.

## A source mod folder

```
mods/<name>/            name: 1-8 chars A-Z 0-9 _  (becomes /CD-ROM/<NAME> on the disc)
  dlls/*.cpp            server game code: added to halflife.lib; same file name = replaces the SDK file
  cl_dlls/*.cpp         client game code: same rules for client.lib
  data/...              files copied to /<NAME>/ on the disc (names upper-cased)
```

Build and boot: `python tools\build_dc.py --mod mods\<name> --gdi out\<name> --run`

## What the build does for you

- `-game <NAME>`: the engine's own GoldSrc search path puts `/CD-ROM/<NAME>` (and `pak0.pak`…) in front of
  `valve`, so mod files override campaign files. The path survives the campaign menu's game switch.
- **Entities:** every `LINK_ENTITY_TO_CLASS(name, Class)` in `dlls/` that the base game lacks is appended to the
  classname table (`obj/Mod_<NAME>/gen/mod_entities.inc`). No hand-edited lists.
- **Save/restore:** every `void SR_Register_<Class>( void )` in `dlls/` is called at startup
  (`mod_saveexports.inc`). Register each `EXPORT` think/touch/use function with
  `SR_REGISTER( "Xxxx", Class, Function )`; start mod codes with `X` so they never collide with the game's.
- **Scripts:** `valve.rc` in `data/` runs at boot (the stock disc has none). `data/maps/<map>.cfg` runs after
  that map loads (mod builds only). Normal GoldSrc `exec`/`alias`/cvars apply.
- **Debugging:** add `--define HLDC_PROFILE=1` to see the last console lines on screen (no console on DC);
  `developer 1` in `valve.rc` shows `ALERT( at_console, ... )`.

## Sample: mods/testmod (original code, no Valve assets)

`hldc_test_greeter` entity; `valve.rc` sets `sv_cheats 1`; `maps/t0a0.cfg` runs `give hldc_test_greeter`.
Verified in Flycast (Hazard Course): mod directory first on the search path, map script executed, entity
spawned from mod code, its think function ran (console overlay).

## Limits (honest list)

- Source mods only. PC x86 DLLs cannot run on the SH-4; port the source into `dlls/` / `cl_dlls/`.
- One mod per disc/EXE. No in-game mod picker.
- Sounds (mod builds): PC ambience loops marked with a `cue ` chunk now loop; the whole sample loops, not from
  the cue offset. WAV files and loop data each have a 128 KiB cap, so headers/metadata make the usable
  sample-data ceiling slightly smaller. Non-loops keep the 64 KiB data limit.
- Blue Shift's `gamedir barney` switch places `BARNEY` above the mod directory.
- **Known issue:** HUD text from `UTIL_HudMessage` / `game_text` (TE_TEXTMESSAGE) did not appear on screen
  in the test; the client receives it. Not yet investigated (may affect the base game too).
- Not built yet: asset converters (PC WAD/MDL/BSP → Dreamcast formats; `utils/` has the original tools),
  raised engine limits, Xash3D extensions.
- Compatibility report: `python -I tools\mod_report.py <PC mod folder>` prints JSON. It gives the game-code class
  (same rules as the build) and the asset findings the engine enforces: BSP/sprite/studio versions, and sounds
  that stream (data > `MAX_SOUNDDATA`) or lose their loop (PC `cue ` loops; Gold loops only on `smpl`).
  `--selftest` checks the parsers. Host-only static checks; they say nothing about RAM/VRAM fit.
