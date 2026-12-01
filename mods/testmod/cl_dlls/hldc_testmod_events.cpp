// TESTMOD client side: registers the event hook the SDK 2.x way (EV_HookEvents via gEngfuncs),
// checks every parameter the server sent, and drives gEngfuncs.pEventAPI the way weapon event
// code does (prediction setup, solid players, hull trace, texture trace, sound). Original code.

#include "hud.h"
#include "util.h"
#include "const.h"
#include "pmtrace.h"
#include "event_args.h"
#include "event_api.h"
#include <math.h>

#ifndef PM_STUDIO_BOX
#define PM_STUDIO_BOX	0x00000002	// pm_defs.h: boxes for studio models
#endif
#ifndef PM_TRACELINE_ANYVISIBLE
#define PM_TRACELINE_ANYVISIBLE 0	// WON-era SDK values
#define PM_TRACELINE_PHYSENTSONLY 1
#endif

extern "C" void Con_Printf( char *fmt, ... );

static void EV_HLDCTest( struct event_args_s *args )
{
	event_api_t		*ev = gEngfuncs.pEventAPI;
	pmtrace_t		tr;
	float			start[3], end[3], view[3];
	const char		*tex;
	int				params, traced, model, local;

	params = args->fparam1 == 1.5f && args->fparam2 == -2.25f && args->iparam1 == 42 && args->iparam2 == -7
		&& args->bparam1 == 1 && args->bparam2 == 0 && args->entindex > 0;
	Con_Printf( "TESTMOD event: %s ent %d f %.2f %.2f i %d %d b %d %d\n", params ? "PASS" : "FAIL",
		args->entindex, args->fparam1, args->fparam2, args->iparam1, args->iparam2, args->bparam1, args->bparam2 );

	if ( !ev || ev->version != EVENT_API_VERSION )
	{
		Con_Printf( "TESTMOD event_api: FAIL (missing or wrong version)\n" );
		return;
	}

	// The usual weapon-event sequence: trace from the event origin straight down to the floor.
	start[0] = args->origin[0]; start[1] = args->origin[1]; start[2] = args->origin[2] + 16;
	end[0] = start[0]; end[1] = start[1]; end[2] = start[2] - 4096;

	ev->EV_SetUpPlayerPrediction( 0, 1 );
	ev->EV_PushPMStates();
	ev->EV_SetSolidPlayers( -1 );
	ev->EV_SetTraceHull( 2 );
	ev->EV_PlayerTrace( start, end, PM_STUDIO_BOX, -1, &tr );
	tex = ev->EV_TraceTexture( tr.ent, start, end );
	{
		pmtrace_t before, after, anyTrace, physTrace, ignoredTrace;
		pmtrace_t badFlagsTrace, badHullTrace, nullStartTrace;
		pmtrace_t *trace;
		int restored, invalidOK, traceLineOK, planesValid;

		ev->EV_SetTraceHull( 1 );
		ev->EV_PlayerTrace( start, end, PM_STUDIO_BOX, -1, &before );
		trace = gEngfuncs.PM_TraceLine ? gEngfuncs.PM_TraceLine( start, end, PM_TRACELINE_ANYVISIBLE, 2, -1 ) : NULL;
		if ( trace ) anyTrace = *trace; else memset( &anyTrace, 0, sizeof(anyTrace) );
		ev->EV_PlayerTrace( start, end, PM_STUDIO_BOX, -1, &after );
		planesValid = !before.allsolid && !before.startsolid && before.fraction < 1.0f
			&& !after.allsolid && !after.startsolid && after.fraction < 1.0f;
		restored = before.allsolid == after.allsolid && before.startsolid == after.startsolid
			&& before.inopen == after.inopen && before.inwater == after.inwater
			&& before.ent == after.ent && before.hitgroup == after.hitgroup
			&& fabs( before.fraction - after.fraction ) < 0.001f
			&& fabs( before.endpos[0] - after.endpos[0] ) < 0.01f
			&& fabs( before.endpos[1] - after.endpos[1] ) < 0.01f
			&& fabs( before.endpos[2] - after.endpos[2] ) < 0.01f
			&& (!planesValid || (fabs( before.plane.dist - after.plane.dist ) < 0.01f
				&& fabs( before.plane.normal[0] - after.plane.normal[0] ) < 0.001f
				&& fabs( before.plane.normal[1] - after.plane.normal[1] ) < 0.001f
				&& fabs( before.plane.normal[2] - after.plane.normal[2] ) < 0.001f));

		ev->EV_SetTraceHull( 2 );
		ev->EV_SetSolidPlayers( gEngfuncs.GetMaxClients() );
		trace = gEngfuncs.PM_TraceLine ? gEngfuncs.PM_TraceLine( start, end, PM_TRACELINE_PHYSENTSONLY, 2, -1 ) : NULL;
		if ( trace ) physTrace = *trace; else memset( &physTrace, 0, sizeof(physTrace) );
		/* Physent 0 is world; this fixture must hit a non-world target to test ignoring it. */
		trace = (gEngfuncs.PM_TraceLine && physTrace.ent > 0)
			? gEngfuncs.PM_TraceLine( start, end, PM_TRACELINE_PHYSENTSONLY, 2, physTrace.ent ) : NULL;
		if ( trace ) ignoredTrace = *trace; else memset( &ignoredTrace, 0, sizeof(ignoredTrace) );

		trace = gEngfuncs.PM_TraceLine ? gEngfuncs.PM_TraceLine( start, end, 99, 2, -1 ) : NULL;
		if ( trace ) badFlagsTrace = *trace; else memset( &badFlagsTrace, 0, sizeof(badFlagsTrace) );
		trace = gEngfuncs.PM_TraceLine ? gEngfuncs.PM_TraceLine( start, end, PM_TRACELINE_PHYSENTSONLY, 3, -1 ) : NULL;
		if ( trace ) badHullTrace = *trace; else memset( &badHullTrace, 0, sizeof(badHullTrace) );
		trace = gEngfuncs.PM_TraceLine ? gEngfuncs.PM_TraceLine( NULL, end, PM_TRACELINE_PHYSENTSONLY, 2, -1 ) : NULL;
		if ( trace ) nullStartTrace = *trace; else memset( &nullStartTrace, 0, sizeof(nullStartTrace) );
		invalidOK = badFlagsTrace.ent == -1 && badFlagsTrace.fraction == 1.0f
			&& badHullTrace.ent == -1 && badHullTrace.fraction == 1.0f
			&& nullStartTrace.ent == -1 && nullStartTrace.fraction == 1.0f
			&& fabs( nullStartTrace.endpos[2] - end[2] ) < 0.01f;
		traceLineOK = restored && anyTrace.ent >= 0 && anyTrace.fraction < 1.0f && physTrace.fraction < 1.0f
			&& physTrace.ent > 0 && ignoredTrace.ent != physTrace.ent
			&& ignoredTrace.fraction >= physTrace.fraction && invalidOK;
		Con_Printf( "TESTMOD PM_TraceLine: %s any %.3f phys %.3f ignored %.3f restore %s invalid %s\n",
			traceLineOK ? "PASS" : "FAIL", anyTrace.fraction, physTrace.fraction,
			ignoredTrace.fraction, restored ? "PASS" : "FAIL", invalidOK ? "PASS" : "FAIL" );
	}
	ev->EV_SetTraceHull( 2 );
	ev->EV_PopPMStates();

	traced = tr.fraction < 1.0f && !tr.allsolid;
	model = ev->EV_FindModelIndex( "models/player.mdl" );
	local = ev->EV_IsLocal( args->entindex - 1 );
	ev->EV_LocalPlayerViewheight( view );
	ev->EV_PlaySound( args->entindex, args->origin, CHAN_ITEM, "weapons/ric1.wav", 1.0f, ATTN_NORM, 0, PITCH_NORM );

	Con_Printf( "TESTMOD event_api: %s floor %.0f units, ent %d, tex %s, player.mdl %d, local %d, view %.0f\n",
		traced && tex && model > 0 ? "PASS" : "FAIL", tr.fraction * 4112.0f, ev->EV_IndexFromTrace( &tr ),
		tex ? tex : "(none)", model, local, view[2] );

	// Client engine functions SDK 2.x HUD code calls through gEngfuncs.
	{
		int				idx = 0;
		struct model_s	*mdl = gEngfuncs.CL_LoadModel( "models/player.mdl", &idx );
		const char		*dir = gEngfuncs.pfnGetGameDirectory();
		const char		*lvl = gEngfuncs.pfnGetLevelName();
		const char		*key = gEngfuncs.Key_LookupBinding( "+attack" );
		int ok = gEngfuncs.GetLocalPlayer() != NULL && gEngfuncs.GetClientTime() > 0.0f
			&& !stricmp( dir, "testmod" ) && strstr( lvl, "t0a0" ) && mdl && idx == model
			&& gEngfuncs.pfnGetCvarPointer( "sv_cheats" ) && gEngfuncs.pfnGetCvarFloat( "sv_cheats" ) == 1.0f
			&& gEngfuncs.GetMaxClients() == 1 && gEngfuncs.pfnRandomLong( 5, 5 ) == 5;

		Con_Printf( "TESTMOD clapi: %s dir %s lvl %s mdl %d time %.1f +attack=%s\n", ok ? "PASS" : "FAIL",
			dir, lvl, idx, gEngfuncs.GetClientTime(), key ? key : "-" );
	}
}

/* Dispatched by the real map script, after client initialization. */
static void TestClientCommand( void )
{
	char name[] = "hldc_test_value";
	cvar_t *var = gEngfuncs.pfnRegisterVariable(name, "7", 0);
	int ok = var && gEngfuncs.Cmd_Argc() == 3
		&& !strcmp(gEngfuncs.Cmd_Argv(1), "two words")
		&& !strcmp(gEngfuncs.Cmd_Argv(2), "19")
		&& !*gEngfuncs.Cmd_Argv(-1) && !*gEngfuncs.Cmd_Argv(3);

	name[0] = 'X';  // caller-owned name can now be reused
	if (var)
	{
		cvar_t *entry = gEngfuncs.GetFirstCvarPtr();
		while (entry && entry != var)
			entry = entry->next;
		ok = ok && entry && gEngfuncs.pfnRegisterVariable("HLDC_TEST_VALUE", "0", 0) == var
			&& !gEngfuncs.pfnRegisterVariable("hldc_test_args", "0", 0)
			&& !gEngfuncs.pfnAddCommand("HLDC_TEST_VALUE", TestClientCommand)
			&& !gEngfuncs.pfnAddCommand("HLDC_TEST_ARGS", TestClientCommand);
		gEngfuncs.Cvar_Set("hldc_test_value", gEngfuncs.Cmd_Argv(2));
		ok = ok && var->value == 19.0f;
		if (!strcmp(var->string, "19"))
			gEngfuncs.Cvar_Set("hldc_test_value", var->string + 1);
		ok = ok && var->value == 9.0f;
		gEngfuncs.Cvar_SetValue("hldc_test_value", -2.5f);
		ok = ok && var->value == -2.5f;
	}

	/* GetSpritePointer: load a HUD sprite, resolve the model, reject invalid handles. */
	{
		HSPRITE_t h = gEngfuncs.pfnSPR_Load("sprites/640hud1.spr");
		struct model_s *spr = gEngfuncs.GetSpritePointer ? gEngfuncs.GetSpritePointer(h) : NULL;
		int spr_ok = h > 0 && spr != NULL
			&& gEngfuncs.GetSpritePointer(0) == NULL
			&& gEngfuncs.GetSpritePointer((HSPRITE_t)-1) == NULL
			&& gEngfuncs.GetSpritePointer((HSPRITE_t)9999) == NULL;
		/* A second lookup must still return the same model (handle still live). */
		if (spr_ok && gEngfuncs.GetSpritePointer(h) != spr)
			spr_ok = 0;
		Con_Printf("TESTMOD GetSpritePointer: %s handle %d model %p\n",
			spr_ok ? "PASS" : "FAIL", (int)h, (void *)spr);
		ok = ok && spr_ok;
	}
	Con_Printf("TESTMOD client command: %s\n", ok ? "PASS" : "FAIL");
}

void EV_HookEvents( void )
{
	if (!gEngfuncs.pfnAddCommand("hldc_test_args", TestClientCommand))
		Con_Printf("TESTMOD client command: registration failed\n");
	gEngfuncs.pfnHookEvent( "events/hldc_test.sc", EV_HLDCTest );
}
