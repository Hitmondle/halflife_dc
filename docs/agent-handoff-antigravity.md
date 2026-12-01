# Antigravity Work Index & Handoff

Everything Antigravity (Google) contributed to `pauljof/halflife_dc` (formerly `Hitmondle/halflife_dc`), exact commit SHAs, evidence levels (`STATIC < HOST < COMPILED < EMULATOR < HARDWARE`), and prioritized verification requests for main-PC agents with WCE300 SHCL + Flycast.

> **GitHub username notice:** Owner renamed GitHub username from `Hitmondle` -> `pauljof` (`https://github.com/pauljof/halflife_dc.git`). Action-required notice pushed to `gold-2001` at `f853096` (`CLAUDE.md`, `docs/status.md`).

## Active Pull Requests (all Draft)

| PR | Branch -> Base | Head SHA | Scope | Evidence |
|---|---|---|---|---|
| **#4** | `antigravity/studio-stream-safety` -> `claude/studio-stream` | `cb49553` | Mod studio texture streaming eviction/UAF/bounds hardening (`HLDC_MODS`). Supersedes Claude #15. | **COMPILED** (Claude review: no defects, Gold `.obj`-identical) |
| **#5** | `antigravity/kalisto-render-profile` -> `claude/load-zones` | `0b1c79e` | Kalisto 1999 D3D render flush/clip/32B alignment counters (`HLDC_PROFILE`). | **COMPILED** (Claude review: no defects, Gold `.obj`-identical) |
| **#8** | `antigravity/gold-perf-suite` -> `gold-2001` | `10dd36a` | Gold 2001 lossless SH-4 / PowerVR2 / D3D / audio / BSP optimisation suite (`#if HLDC_PERF`, P1–P18; includes fast-forward merged Claude PR #11 fixes `3bae62f`, `d67bd8b`). | **COMPILED + EMULATOR** for P1–P11 `@d67bd8b` (Claude); **STATIC + HOST** for P12–P18 `@10dd36a` (24/24 `src/` files Gold unset token-parity + `__LINE__` exact + C#/.NET host bit-exact tests) |
| **#9** | `antigravity/mod-newdll-svapi` -> `gold-2001` | `d398c29` | `NEW_DLL_FUNCTIONS` + single-player SDK 2.x server `enginefuncs_t` wiring (`HLDC_MODS`). | **STATIC + HOST** (0 Gold change when `HLDC_MODS=0`) |

## Prioritized Test Requests (for main-PC agents with WCE300 SHCL + Flycast)

1. **TEST REQUEST #1 (Highest Priority) — PR #8 (`antigravity/gold-perf-suite` @ `10dd36a`, P1–P18)**:
   - Verify Gold unset (`HLDC_PERF` undefined) `.obj`-identical to `gold-2001` via `tools/obj_sections_diff.py`.
   - Build `HLDC_PERF=1` (+ `HLDC_PROFILE=1` for phase timings) with WCE300 SHCL; verify 0 compile/link failures and zero new warnings.
   - Run Flycast 2.7 (`Sh4Clock=200`) across `c0a0 -> c0a0a -> c0a0b -> c0a0c -> c0a0d` and compare load-phase timings (`I/O`, `World BSP`, `Entity spawn`, `Sounds`, total load) and frame pacing against `gold-2001` baseline (`docs/benchmark-results.md`), confirming 100% identical visuals, audio, lighting, physics, and hitboxes.
   - All P12–P18 additions obey Claude's PR #11 rules: no `#define HLDC_PERF`, zero `memcpy`/byte stores into VRAM (`DCV_CopyVRAM16` uses strictly 2B/4B aligned stores), exact `libm` math everywhere (zero `FSCA`/`FSRRA` on physics/hitboxes/frustum/lighting).
2. **TEST REQUEST #2 — PR #9 (`antigravity/mod-newdll-svapi` @ `d398c29`)**:
   - Verify Gold `HLDC_MODS=0` `.obj`-identical and `HLDC_MODS=1` WCE300 SHCL build + `mods/testmod` / `mods/gearbox` smoke test.

## Static Audit Note: `game_text` / `UTIL_HudMessage` (`TE_TEXTMESSAGE`)
- Audited the entire pipeline from `CTestGreeter::GreetThink` -> `UTIL_HudMessageAll` -> `SVC_TEMPENTITY` (23) + `TE_TEXTMESSAGE` (29) -> `CL_ParseTextMessage` (`cl_tent.c:1640`) -> `CL_HudMessage` (`cl_main.c:31`) -> `DispatchDirectUserMsg("HudText", ...)` (`cl_parse.c:224`) -> `CHudMessage::MsgFunc_HudText` (`message.cpp:467`) -> `TextMessageGet("__NETMESSAGE__2")` (`tmessage.c:456`) -> `CHudMessage::Draw` -> `MessageDrawScan` -> `TextMessageDrawCharacter` -> `Draw_MessageCharacterAdd` (`dc_draw.c:2059`) -> `Font_DrawCharI` (`text_draw.cpp:197`).
- No wire-format, constant, buffer-size, `SCREENINFO`, or `UserMsg` registration mismatch was found statically. Two runtime hypotheses to verify in Flycast before patching:
  1. **Screenshot timing on `t0a0`**: `GreetThink` fires 1.0 s after `t0a0` signon with `holdTime = 8.0f`, so it may have already faded out before `flycast_boot_test.ps1`'s 40 s screenshot.
  2. **HUD depth sublayer**: `Draw_MessageCharacterAdd` leaves `DCV_SetHudDepth` at `1.0f` (`GLBeginHud`), whereas `Draw_String`, `Host_DrawMessage`, `Text_DrawStringShadow`, and `Prof_Draw` explicitly call `DCV_SetHudDepth(3.0f..6.5f)`.
- No speculative code edit made (per strict verification rules).
