# GoldSrc mod protocols on the Dreamcast engine

Which engine<->mod interfaces PC GoldSrc mods (WON 1.1+, Steam) rely on, what the 2001 Dreamcast engine has,
and what mod builds (`HLDC_MODS`) add. The Gold 2001 build compiles none of the additions (checked: `.text`
byte-identical after every change).

References: Valve's Half-Life SDK headers (`eiface.h`, `cdll_int.h`, `event_api.h`, `r_efx.h`, `triangleapi.h`,
`demo_api.h`, `net_api.h`; Half-Life 1 SDK licence, same as this tree) define the interfaces. Xash3D FWGS
(GPLv3) was read only to confirm behaviour (event delivery rules, client event queue); **no Xash code is used** —
GPL code cannot be combined with this SDK-licensed tree. All implementations here are written for this engine.

Measured with `python -I tools\interface_gap.py <hlsdk-portable clone> opfor [--list]` (members the DC tree provides):

| Interface | Direction | SDK 2.x | DC before | Mod builds now |
|---|---|---|---|---|
| `DLL_FUNCTIONS` | engine -> game | 50 | 34 | 34 |
| `NEW_DLL_FUNCTIONS` | engine -> game | 5 | 0 | 0 |
| `enginefuncs_t` | game -> engine | 161 | 120 | **122** (PRECACHE_EVENT, PLAYBACK_EVENT_FULL) |
| `cl_enginefunc_t` | client -> engine | 131 | 49 | **85**, all filled in the table (see below) |
| `event_api` | client -> engine | 27 | 0 | **27** (all; see below) |
| `efx_api` (temp entities) | client -> engine | 78 | 65 | 65 |
| `tri_api` | client -> engine | 19 | 4 | 4 |
| `demo_api` | client -> engine | 4 | 0 | 0 |
| `net_api` | client -> engine | 11 | 1 | 1 |

## Done: client event protocol (`src/engine/hldc_events.c`)
Used by every SDK 2.x mod's weapons (sounds, muzzle flash, shells), trains, vehicles.
- Server: `PRECACHE_EVENT` (256 events, names sent at connect; late precache broadcast instead of the PC error),
  `PLAYBACK_EVENT_FULL` with PC delivery rules: FEV_CLIENT never sent, FEV_GLOBAL to all, otherwise PAS of the
  origin (all clients in single player, like DC sounds), FEV_HOSTONLY, FEV_RELIABLE vs datagram, delay,
  origin/angles/velocity/ducking from the invoker when not given.
- **DC rule:** FEV_NOTHOST is ignored. On PC the invoker's own client predicted the effect; the DC client does no
  weapon prediction, so skipping it would leave players unable to see/hear their own weapons.
- Wire: one free message id (21, the PC reliable-event id) with a sub-type byte; user messages unaffected.
- Client: 64-slot queue (reliable events displace unreliable ones when full), fire at `cl.time + delay`,
  dispatch by name to hooks from `gEngfuncs.pfnHookEvent`; client-side `pfnPlaybackEvent` fires locally.
- Mod builds now fill `cl_enginefunc_t` and call the client's `Initialize`, which calls the SDK's
  `EV_HookEvents()` (generated empty when a mod has no client event code).
- **Verified in Flycast:** test mod entity -> late precache -> reliable playback with 0.5 s delay -> client hook
  checked every parameter: `TESTMOD event: PASS ent 55 f 1.50 -2.25 i 42 -7 b 1 0`.

## Done: client event API (`gEngfuncs.pEventAPI`, `hldc_events.c`)
All 26 functions of SDK `event_api.h` v1, on the engine's own client prediction, sound and BSP code:
sounds by name/entity/channel, model and event index lookups, local player (ducking from the predicted frame,
view height, three DC hulls), prediction setup + Push/Pop + solid players + hull, player traces (ignored physents
are moved out of the world for the trace, so result indices stay valid), weapon animation (same as
svc_weaponanim), texture/surface traces on any brush physent (rotation handled like the server's TraceTexture),
KillEvents, client-side precache/playback. DC notes: StopSound stops by entity+channel (one sound per channel);
bounds clamp to the DC's three player hulls. `pmtrace_t`/`physent_t` got their SDK struct tags (layout unchanged).
**Verified in Flycast:** weapon-style sequence from an event -> `TESTMOD event_api: PASS floor 52 units,
ent 18, tex tmnl_lgtbrd2, player.mdl 220, local 0, view 28`.

## Done: client engine table (`src/engine/hldc_clapi.c`)
Mod builds now hand the client a **filled** `cl_enginefunc_t`: all 30 members the DC table had (sprites,
FillRGBA, screen info, crosshair, cvars incl. name/value/flags registration, commands, user messages,
player info, sounds by name/index, text messages, console strings) plus the SDK 2.x members HUD and event
code use most: GetLocalPlayer, GetViewModel, GetEntityByIndex, GetClientTime/OldTime, Get/SetViewAngles,
GetMaxClients, GetLevelName, GetGameDirectory, GetCvarPointer, COM_ParseFile, ServerInfo/PlayerInfo
_ValueForKey, Con_NPrintf, CheckParm, GetClientMaxspeed, IsNoClipping, WeaponAnim, CL_LoadModel,
GetModelByIndex, GetGravity, Key_LookupBinding, Con_IsVisible, Get/SetScreenFade, PlaySoundByNameAtLocation/
AtPitch, COM_LoadFile/FreeFile, RandomFloat/Long. DC note: Con_NPrintf goes to the console (no numbered notify
area on DC). **Verified in Flycast:** `TESTMOD clapi: PASS dir TESTMOD lvl maps/t0a0.bsp mdl 220 time 2.7 +attack=ENTER`.

Engine fix found by that test: in a source-mod build the campaign menu's `startgame valve` made `valve` the
game directory. Now the mod stays the game directory (its saves, configs, GetGameDirectory), as with `-game`
on PC. Side effect to optimise later: Hazard Course load 5.03 s -> 6.56 s (+34 reads) because lookups now
search the mod directory first.

Build-tool fixes found on the way: objects are rebuilt when anything they include changes, a failed compile
can no longer link a stale object, and merged mod trees keep source timestamps (incremental mod build 5 s).

## SDK client commands and cvars (host-tested)

Valve's `engine/APIProxy.h` at `b1b5cf5` supplies the member names and signatures.
FWGS Xash3D at `5d406526`, `engine/client/dll_int/cl_game.c` and
`engine/common/cmd.c`, was cross-referenced for client registration, command ownership,
and dispatch behaviour. Implementation uses the DC engine's own lists and parser.

| SDK call | Dreamcast mod-build behaviour |
|---|---|
| `Cmd_Argc`, `Cmd_Argv` | Direct DC parser calls. Quoted arguments stay together. Out-of-range indices return an empty string. |
| `Cvar_Set`, `Cvar_SetValue` | Direct DC setters for registered variables. The string setter accepts the current value or a substring of it. Numeric formatting uses DC's existing precision. |
| `GetFirstCvarPtr` | Returns the current head of the DC cvar list. Follow `next` to enumerate. |
| `pfnRegisterVariable` | Returns the live cvar pointer, reuses existing registrations and rejects command collisions. The engine owns a copy of each new name. |
| `pfnAddCommand` | Registers a HUD-owned command that can be removed at client shutdown. Returns 1 on success and 0 on invalid input or collision. The DC port rejects existing commands, including those Xash might mark overridable. |

The five new table members above supplement the earlier table snapshot. The last two rows
correct existing members. These names apply to a client recompiled against the shared DC
header. The test command in the Hazard Course map script checks the adapter through
`gEngfuncs`. See the latest status entry for verification and remaining target checks.

## Next, in order of how many mods need it
1. Remaining `cl_enginefunc_t` members: mostly VGUI, Steam/tracker, career/tutor, mouse/filter; the useful ones
   (PM_TraceLine, CL_CreateVisibleEntity, GetSpritePointer, pfnDrawString, LoadMapSprite) as mods need them.
2. `efx_api` remainder (13) and `tri_api` (15): custom effects and HUD triangles.
3. `NEW_DLL_FUNCTIONS`: OnFreeEntPrivateData, GameShutdown, ShouldCollide (engine calls them when present).
4. `enginefuncs_t` remainder that single-player mods use: Cvar_DirectSet, AddServerCommand, GetPlayerAuthId
   ("LOOPBACK"), CheckParm, GetFileSize, SetGroupMask/groupinfo, Get/SetPhysicsKeyValue, SequenceGet/
   PickSentence, CreateInstancedBaseline, SetFatPVS/PAS/CheckVisibility.
5. `DLL_FUNCTIONS` prediction/networking members (AddToFullPack, UpdateClientData, GetWeaponData, CmdStart/End,
   RegisterEncoders + Delta*): only needed with client-side prediction and delta networking, which the DC engine
   does not have; mods work without them (server-authoritative weapons, events as above).

## Out of scope (with reason)
- `demo_api`, `net_api` (server browser), voice, VGUI, career/tutor functions: PC/Steam front-end and
  Counter-Strike: Condition Zero features, no equivalent on the console.
- Running PC x86 game DLLs: impossible on SH-4; mods need their game code as source (see mod-compatibility.md).
