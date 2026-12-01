# Benchmark results

Evidence levels: **E** = Flycast emulator (provisional; frame timing NOT representative of hardware),
**H** = physical Dreamcast. Build: `obj/WCE300Prof` (`HLDC_PROFILE=1`, otherwise identical code to release).

## Flycast settings used
`D:\Flycast\emu.cfg` unchanged: Sh4Clock=200, dynarec, vsync on, DupeFrames/DelayFrameSwapping/FramePacing on,
internal res 480. Disc mastered with `utils\buildgdi.exe -rebuild` (file LBAs differ from the prototype).

## 2026-11-29 — baseline (unmodified source, WCE300 compiler, LINK 6.01) — E
Half-Life campaign, Easy, no input (tram ride), timings from the on-screen overlay.

| Map | Load total | Disc I/O | ReadFile calls | KB read | Spikes >50 ms | Worst frame |
|---|---|---|---|---|---|---|
| c0a0  | 4.58 s | 2.25 s | 313 | 5397 | 13 | 284 ms |
| c0a0a | 2.97 s | 1.12 s | 122 | 3257 | 9  | 146 ms |
| c0a0b | 4.45 s | 1.60 s | 145 | 3764 | 18 | 138 ms |
| c0a0c | 4.79 s | 1.21 s | 124 | 3146 | 26 | 169 ms |
| c0a0e | 3.25 s | 1.32 s | 110 | 2863 | 8  | 104 ms |

Load = `SV_SpawnServer` entry → client signon complete. I/O = time inside `ReadFile` (sys_dc.c).

Observations:
- 50–75 % of each load is **not** disc I/O → CPU-side processing dominates (candidates: zlib inflate,
  WAD/texture conversion + VRAM upload, model setup, entity spawn, allocator purges).
- Gameplay spikes seen on screen (52–84 ms) had 0–2 ms of disc I/O → not drive stalls.
- Emulator runs the tram at ~59 fps (16.6 ms); real hardware is known to be much slower, so
  frame-rate work must be validated on hardware. Spike counts and load breakdown are still useful leads.

## 2026-12-01 - load-phase zones (Claude, `claude/load-zones` merged with sky/wav for the disc) - E
Gold profile build (`HLDC_PROFILE=1`, `HLDC_MODS` off), Flycast 2.7, Sh4Clock 200, new game, Easy, tram ride, single run.
Zones are inclusive (entity spawn includes the model/sound precaches it triggers; zip includes the outgoing changelevel save).

| Map | Load | Disc I/O | World BSP | Models | Entity spawn | Sounds | Zip |
|---|---|---|---|---|---|---|---|
| c0a0  | 4.58 s | 2.25 s | 1027 ms | 312 ms | 756 ms | 820 ms | 0 ms |
| c0a0b | 4.43 s | 1.59 s | 1066 ms | 478 ms | 947 ms | 138 ms | 140 ms |
| c0a0c | 4.80 s | 1.25 s | 1293 ms | 581 ms | 1287 ms | 102 ms | 147 ms |
| c0a0d | 3.55 s | 0.94 s | 843 ms | 511 ms | 964 ms | 89 ms | 365 ms |

Reading: world BSP load (0.8-1.3 s) and entity spawn (0.8-1.3 s) are the largest phases. The transition save's zlib
(level 5, 0.14-0.37 s) is a measurable fixed cost. Sounds are heavy only on the first map. c0a0a was not captured.
Next optimisation candidates by size: world BSP piecewise load (lump reads and conversion), then entity spawn/precache.
Emulator timing is provisional (see above). Captures: `E:\hldc-gold-2001\work\claude-boot-zones2`.
