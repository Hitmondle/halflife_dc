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
| USS Darkstar | Half-Life's | **Works** (sky falls back to desert) | E: `dsintro` loads and renders | sky TGA → PVR converter |
| Half-Life: Uplink | Half-Life's | Builds; textures from `hldemo.wad`, `sample.wad` missing on this PC | B | the two WADs (from an Uplink install) |
| Poke646 | custom | Maps load, custom weapons/monsters missing | B | port `hlsdk-portable/poke646` |
| Afraid of Monsters / DC | custom | as above | - | port `hlsdk-portable/aom`, `aomdc`; AoMDC is 609 MB, disc space tight |
| They Hunger | custom (`einar.dll`) | as above | - | port `hlsdk-portable/theyhunger` |
| Opposing Force | custom (`opfor.dll`) | as above | - | port `hlsdk-portable/opfor` |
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

## Known gaps
- HUD text from `game_text` / `UTIL_HudMessage` does not show (client receives it; under investigation).
- Mod skies: replaced by the stock desert sky; mod menu art (`gfx/shell`) is not used — mods appear on the
  Dreamcast-style Mods page instead.
- RAM/VRAM: large PC maps may exceed 16 MB RAM / 8 MB VRAM; not yet measured.
