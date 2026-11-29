// TESTMOD sample entity for the HLDC mod framework. Original code, no Valve assets.
// Proves: mod game code compiles for SH-4, a new classname resolves through the
// generated entity table, its think function survives save/restore through the
// generated save table, and per-map scripts can spawn it.

#include "extdll.h"
#include "util.h"
#include "cbase.h"

class CTestGreeter : public CPointEntity
{
public:
	void Spawn( void );
	void EXPORT GreetThink( void );
};

LINK_ENTITY_TO_CLASS( hldc_test_greeter, CTestGreeter );

// Mod save codes use an "X" prefix so they never collide with the game's two-letter codes.
void SR_Register_CTestGreeter( void )
{
	SR_REGISTER( "XTG1", CTestGreeter, GreetThink );
}

void CTestGreeter::Spawn( void )
{
	ALERT( at_console, "TESTMOD: hldc_test_greeter spawned\n" );
	SetThink( &CTestGreeter::GreetThink );
	pev->nextthink = gpGlobals->time + 1.0f;
}

void CTestGreeter::GreetThink( void )
{
	hudtextparms_t tp;

	ALERT( at_console, "TESTMOD: GreetThink\n" );
	memset( &tp, 0, sizeof(tp) );
	tp.x = -1;			// centred
	tp.y = 0.3f;
	tp.r1 = 255; tp.g1 = 200; tp.b1 = 0; tp.a1 = 255;
	tp.fadeinTime = 0.2f;
	tp.holdTime = 8.0f;
	tp.fadeoutTime = 0.5f;
	tp.channel = 1;
	UTIL_HudMessageAll( tp, "TESTMOD: custom SH-4 entity hldc_test_greeter is alive" );

	UTIL_Remove( this );
}
