// TESTMOD client side: registers the event hook the SDK 2.x way (EV_HookEvents via gEngfuncs)
// and checks every parameter the server sent. Original code.

#include "hud.h"
#include "util.h"
#include "event_args.h"

extern "C" void Con_Printf( char *fmt, ... );

static void EV_HLDCTest( struct event_args_s *args )
{
	int ok = args->fparam1 == 1.5f && args->fparam2 == -2.25f && args->iparam1 == 42 && args->iparam2 == -7
		&& args->bparam1 == 1 && args->bparam2 == 0 && args->entindex > 0;

	Con_Printf( "TESTMOD event: %s ent %d f %.2f %.2f i %d %d b %d %d\n", ok ? "PASS" : "FAIL",
		args->entindex, args->fparam1, args->fparam2, args->iparam1, args->iparam2, args->bparam1, args->bparam2 );
}

void EV_HookEvents( void )
{
	gEngfuncs.pfnHookEvent( "events/hldc_test.sc", EV_HLDCTest );
}
