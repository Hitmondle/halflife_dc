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
| `cl_enginefunc_t` | client -> engine | 131 | 49 | **87** (GetSpritePointer and PM_TraceLine; see below; static source count, checker not rerun) |
| `NEW_DLL_FUNCTIONS` | engine -> game | 5 | 0 | **3** (`OnFreeEntPrivateData`, `GameShutdown`, `ShouldCollide`; STATIC) |
| `enginefuncs_t` | game -> engine | 161 | 120 | **131** (+`PRECACHE_EVENT`, `PLAYBACK_EVENT_FULL`, `AddServerCommand`, `CheckParm`, `GetFileSize`, `Cvar_DirectSet`, `GetPlayerAuthId`, `SetGroupMask`, `SetFatPVS`, `SetFatPAS`, `CheckVisibility`; STATIC) |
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
  dispatch by name via `CL_HookEvent` / `gEngfuncs.pfnHookEvent`.
- `event_args_t` layout matches SDK 2.x (including velocity and ducking).

## Done: client event API (`gEngfuncs.pEventAPI`, `hldc_events.c`)
All 27 `event_api_t` members for `HLDC_MODS` builds. Weapon events use the prediction setup / solid players /
hull trace / texture trace / sound path through this table. Version is `EVENT_API_VERSION`.

## Done: client engine table (`src/engine/hldc_clapi.c`)
`CL_FillEngineFuncs` fills the DC `cl_enginefunc_t` (30 members the port already had) plus SDK 2.x members
needed by HUD and event code. Handed to the client DLL's `Initialize`. Gold never includes this file.

| Member | Notes |
|---|---|
| SPR_* | HUD sprites; load/draw/scissor path already on DC |
| FillRGBA, GetScreenInfo, SetCrosshair | 2D HUD primitives |
| RegisterVariable / GetCvar* / AddCommand | Client commands and cvars (see below) |
| HookUserMsg, ServerCmd, ClientCmd | Message and command routing |
| GetPlayerInfo, PlaySound*, AngleVectors | Common HUD helpers |
| TextMessage*, DrawCharacter, DrawConsoleString* | Font / notify path |
| ConsolePrint, CenterPrint | |
| HookEvent / PrecacheEvent / PlaybackEvent / pEventAPI | Event protocol above |
| GetLocalPlayer / GetViewModel / GetEntityByIndex | Entity access |
| GetClientTime / GetClientOldTime / GetViewAngles / SetViewAngles | Time and view |
| GetMaxClients / GetLevelName / GetGameDirectory | Session info |
| GetCvarPointer / COM_ParseFile / ServerInfo* / PlayerInfo* | Lookup helpers |
| Con_NPrintf / CheckParm / GetClientMaxspeed / IsNoClipping | |
| WeaponAnim / CL_LoadModel / GetModelByIndex / GetGravity | |
| Key_LookupBinding / Con_IsVisible / Get/SetScreenFade | |
| PlaySoundByNameAtLocation / AtPitch | |
| COM_LoadFile / COM_FreeFile | |
| RandomFloat / RandomLong | |
| Cmd_Argc / Cmd_Argv | Argument access for client commands |
| Cvar_Set / Cvar_SetValue | |
| GetFirstCvarPtr | Returns the current head of the DC cvar list. Follow `next` to enumerate. |
| pfnRegisterVariable | Returns the live cvar pointer, reuses existing registrations and rejects command collisions. The engine owns a copy of each new name. |
| pfnAddCommand | Registers a HUD-owned command that can be removed at client shutdown. Returns 1 on success and 0 on invalid input or collision. The DC port rejects existing commands, including those Xash might mark overridable. |
| GetSpritePointer | Returns `model_s*` for a HUD sprite handle; refreshes lastSpawnCount. Invalid handles return NULL. |
| PM_TraceLine | Returns a static `pmtrace_t*`; `usehull` and ignored-entity selection are restored after tracing. `ANYVISIBLE` traces world plus current `cl_visedicts`; `PHYSENTSONLY` uses `pmove.physents`. Invalid pointers, flags, hulls, or entity-list bounds return a no-hit trace. |

The six new table members above supplement the earlier table snapshot. The last two rows
correct existing members. These names apply to a client recompiled against the shared DC
header. The test command in the Hazard Course map script checks the adapter through
`gEngfuncs`. See the latest status entry for verification and remaining target checks.

`PM_TraceLine` keeps the 1999-2000 WON SDK flag values: `PM_TRACELINE_ANYVISIBLE` is 0 and
`PM_TRACELINE_PHYSENTSONLY` is 1. The Valve 1996-2002 source snapshot reverses those two
values; this port deliberately follows the earlier WON-era header for its initial compatibility
target. The 1999-2000 declaration is in the [P4 HL `pm_defs.h`](https://swarm.workshop.perforce.com/files/guest/samwise/p4hl/src/pm_shared/pm_defs.h?v=1); the later order is in [ValveSoftware/halflife `pm_defs.h`](https://github.com/ValveSoftware/halflife/blob/master/pm_shared/pm_defs.h). Do not pass these values as `PM_PlayerMove` trace flags. `ANYVISIBLE` builds a bounded trace list from current rendered entities (including temporary render-only and non-solid modeled entities) plus world; the result pointer is overwritten by the next call. No reference implementation code was copied.

## Added (STATIC, target compile/runtime pending): `NEW_DLL_FUNCTIONS` & single-player `enginefuncs_t` (`src/engine/hldc_svapi.c`)
- **`NEW_DLL_FUNCTIONS`** (`OnFreeEntPrivateData`, `GameShutdown`, `ShouldCollide`): `NEW_DLL_FUNCTIONS` struct declared in `src/engine/eiface.h` under `HLDC_MODS`; registered via `HLDC_RegisterNewDLLFunctions` (compatible with `HLDC_FULLGAME` glue `GetNewDLLFunctions` and source mods). Dispatched from `FreeEntPrivateData` (`pr_edict.c`), `Host_Shutdown` (`host.c`), `SV_ClipToLinks`/`SV_TouchLinks` (`world.c`), and `SV_PushMove`/`SV_PushRotate` (`sv_phys.c`). Defaults to no-op / collide (`1`) when unregistered.
- **Single-player `enginefuncs_t` helpers** (`PF_AddServerCommand`, `PF_CheckParm`, `PF_GetFileSize`, `PF_Cvar_DirectSet`, `PF_GetPlayerAuthId`, `PF_SetGroupMask` + `groupinfo` filtering in `world.c` reset on map load, `PF_SetFatPVS`, `PF_SetFatPAS` via `CM_LeafPAS`, `PF_CheckVisibility` via `leafnums` / `CM_HeadnodeVisible`): compiled into `host.c` via `hldc_events.c` only when `HLDC_MODS` is set, and exposed in `src/halflife/enginecallback.h`.

## Next, in order of how many mods need it
1. Remaining `cl_enginefunc_t` members: mostly VGUI, Steam/tracker, career/tutor, mouse/filter; the useful ones
   (CL_CreateVisibleEntity, pfnDrawString, LoadMapSprite) as mods need them. `PM_TraceLine` is implemented;
   emulator validation and the SDK flag-version caveat remain open.
   **Done:** `GetSpritePointer` — returns the `model_s*` for a HUD sprite handle; refreshes
   `lastSpawnCount` so `SPR_UnloadStale` keeps the image while the mod holds the handle. Invalid
   handles (0 / out of range / empty slot) return NULL.
2. `efx_api` remainder (13) and `tri_api` (15): custom effects and HUD triangles.
3. `NEW_DLL_FUNCTIONS` multiplayer cvar queries (`pfnCvarValue`/`pfnCvarValue2`) only if multiplayer mods need them.
4. `enginefuncs_t` remainder that single-player mods use: Get/SetPhysicsKeyValue, SequenceGet/PickSentence,
   CreateInstancedBaseline.
5. `DLL_FUNCTIONS` prediction/networking members (AddToFullPack, UpdateClientData, GetWeaponData, CmdStart/End,
   RegisterEncoders + Delta*): only needed with client-side prediction and delta networking, which the DC engine
   does not have; mods work without them (server-authoritative weapons, events as above).

## Out of scope (with reason)
- `demo_api`, `net_api` (server browser), voice, VGUI, career/tutor functions: PC/Steam front-end and
  Counter-Strike: Condition Zero features, no equivalent on the console.
- Running PC x86 game DLLs: impossible on SH-4; mods need their game code as source (see mod-compatibility.md).
