/* hlsdk_dc shim: the Dreamcast engine's edict_t layout for SDK 2.x game code (mod builds).
 * Same member names as the SDK's edict.h, Dreamcast order. The engine-private baseline is an opaque block;
 * game code never touches it. hldc_glue_entry.cpp checks every offset against the engine's own values
 * (dc_layout.h, measured with the SH-4 compiler by build_dc.py) and fails the build on any difference. */
#if !defined( EDICT_H )
#define EDICT_H

#define MAX_ENT_LEAFS	48	/* SDK name kept; the DC engine sizes leafnums itself */

#include "progdefs.h"

struct edict_s
{
	short			free;				/* the engine's qboolean is short; SDK 2.x qboolean is int (4 bytes would overlap num_leafs) */
	short			num_leafs;
	short			leaf_capacity;
	short			*leafnums;
	int				serialnumber;
	link_t			area;
	unsigned char	baseline[132];		/* engine-private entity_state_t */
	float			freetime;
	void			*pvPrivateData;		/* allocated and freed by the engine, used by the game */
	entvars_t		v;
};

#endif
