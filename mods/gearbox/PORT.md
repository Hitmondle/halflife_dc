# gearbox: port of FWGS hlsdk-portable `opfor`

Source: https://github.com/FWGS/hlsdk-portable branch `opfor` @ 7d618678 (merge-base with master 89e83b92).
Licence: Half-Life 1 SDK licence (Valve), same as the rest of this tree.

- merged into the DC file (3-way): 65
- added: 72
- skipped: 9

## Files with merge conflicts (resolve by hand; search for `<<<<<<<`)
none

## Skipped
- cl_dll/CMakeLists.txt: not source
- cl_dll/ev_hldm.cpp: changed upstream file has no DC counterpart
- cl_dll/hl/hl_events.cpp: changed upstream file has no DC counterpart
- cl_dll/hl/hl_weapons.cpp: changed upstream file has no DC counterpart
- cl_dll/view.cpp: changed upstream file has no DC counterpart
- cl_dll/wscript: not source
- dlls/CMakeLists.txt: not source
- dlls/wscript: not source
- pm_shared/pm_shared.c: changed upstream file has no DC counterpart

## Runtime status (Claude, 2026-12-01; Flycast 2.7, Sh4Clock 200; emulator only)

- **Intro (of0a0) stalls.** The scripted intro runs (voice lines, rotor loop, ~36 FPS), but the scenery trains
  look frozen: the same window view at 206/300/330/510 s. The map needs `peak_p3` to be passed 10 times
  (`next_peak` -> `cliff_counter` count 10 -> `chng_to_temp` reroute -> `go_cliff` -> crash -> `end_intro` ->
  `change_level` to of1a1). One scenery lap is 17 s, so this should finish within about 3 min. Static checks
  ruled out: SOLID_NOT pusher physics (moves fine), ServerActivate dispatch (called, glue forwards it),
  edict layout (compile-time checked), `m_activated` init (Spawn clears it). Next: a debug disc logging
  func_train Use/Next and path_corner message fires.
- **of1a1 does not fit in memory.** Console `changelevel of1a1` -> `COM_LoadFile: not enough space for
  models/hgrunt_opfor.mdl`. Measured in of0a0 (`summary`): arena 8,261,472 B, free 386,304, biggest free
  block 182,080. Studio models load whole-file into one transient buffer (hgrunt_opfor 617,080 B) before
  the non-texture part is cached. of1a1's 9 PC models total 3.68 MB of files, of which 2.16 MB stays cached.
  Planned fix (HLDC_MODS): read the non-texture part (up to texturedataindex) and each texture separately
  with COM_LoadFileChunk, so the transient peak becomes kept size + one texture instead of whole file + kept.
  Caution: Mnemo may evict the model's own cache block while texture temps are allocated. Process the
  textures before Cache_Alloc, or lock the block. Must be measured on a debug disc before claiming of1a1 loads.
- Menu path for OpFor in this build: main menu -> Mods -> Opposing Force. "Half-Life" and "Hazard Course"
  start the HL maps under OpFor game code (unsupported; c0a0 hangs while loading).
