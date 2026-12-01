/*
 * hldc_events.c -- GoldSrc client event protocol for HLDC_MODS builds.
 *
 * The 2001 Dreamcast engine predates the PC client event system (PRECACHE_EVENT /
 * PLAYBACK_EVENT_FULL / HookEvent). SDK 2.x mods play weapon sounds, muzzle flashes and
 * shells through it, so mod builds get this implementation. Written for this engine from
 * the public SDK interface (event_args.h, event_flags.h); compiled into host.c only when
 * HLDC_MODS is set, so the Gold 2001 build contains none of it.
 *
 * Wire format: one server message id, svc_hldc_event (21, unused by the DC protocol and the
 * PC protocol's reliable-event id), followed by a sub-type byte:
 *   HLDC_EV_NAME   byte index, string name              (event precache list, at connect)
 *   HLDC_EV_FIRE   short index, short delay*100, args   (reliable or unreliable)
 *
 * Delivery rules (match PC GoldSrc behaviour):
 *   FEV_CLIENT       never sent by the server (client-side only events).
 *   FEV_GLOBAL       every spawned client; otherwise clients whose PAS contains the event
 *                    origin (all clients in single player, as the DC sound code does).
 *   FEV_HOSTONLY     only the invoking player.
 *   FEV_NOTHOST      PC skips the invoker because its client predicted the effect locally.
 *                    The DC client does no weapon prediction, so the invoker still gets it,
 *                    otherwise players would never see or hear their own weapons.
 *   FEV_RELIABLE     reliable channel; else the unreliable datagram (may be dropped).
 *   FEV_UPDATE       client replaces a queued event of the same index from the same entity.
 *   origin/angles    taken from the invoker (origin + view_ofs for PAS) when not supplied.
 */

#include "event_args.h"
#include "event_flags.h"
#include "hldc_svapi.h"

#define HLDC_EV_NAME		0
#define HLDC_EV_FIRE		1

#define HLDC_MAX_EVENTS		256		/* 1-based indices, 0 = none */
#define HLDC_MAX_HOOKS		128
#define HLDC_EVENT_QUEUE	64

typedef void (*hldc_eventhook_t)( event_args_t *args );

/* ---------------------------------------------------------------- server */

static const char	*sv_event_names[HLDC_MAX_EVENTS];

void SV_ClearEventPrecache( void )
{
	memset((void *)sv_event_names, 0, sizeof(sv_event_names));
	HLDC_ResetGroupMask();
}

/* Game code passes string literals that live as long as the EXE, so the name is kept by pointer. */
unsigned short PF_precache_event_I( int type, char *psz )
{
	int i;

	if (!psz || !psz[0])
		return 0;

	for (i = 1; i < HLDC_MAX_EVENTS && sv_event_names[i]; i++)
	{
		if (!Q_strcasecmp(sv_event_names[i], psz))
			return (unsigned short)i;
	}

	if (i == HLDC_MAX_EVENTS)
	{
		Host_Error("PF_precache_event: more than %d events (%s)\n", HLDC_MAX_EVENTS - 1, psz);
		return 0;
	}

	sv_event_names[i] = psz;

	if (sv.state != ss_loading)
	{
		/* PC GoldSrc only allows this during load; here the name is sent to the connected clients instead */
		client_t	*cl;
		int			c;

		Con_DPrintf("PF_precache_event: %s precached after load\n", psz);
		for (c = 0, cl = svs.clients; c < svs.maxclients; c++, cl++)
		{
			if (!cl->active || cl->fakeclient)
				continue;
			MSG_WriteByte(&cl->netchan.message, svc_hldc_event);
			MSG_WriteByte(&cl->netchan.message, HLDC_EV_NAME);
			MSG_WriteByte(&cl->netchan.message, i);
			MSG_WriteString(&cl->netchan.message, psz);
		}
	}
	return (unsigned short)i;
}

/* Called from SV_SendServerinfo: the client learns every index -> name pair before it plays anything. */
void SV_WriteEventNames( sizebuf_t *msg )
{
	int i;

	for (i = 1; i < HLDC_MAX_EVENTS && sv_event_names[i]; i++)
	{
		MSG_WriteByte(msg, svc_hldc_event);
		MSG_WriteByte(msg, HLDC_EV_NAME);
		MSG_WriteByte(msg, i);
		MSG_WriteString(msg, (char *)sv_event_names[i]);
	}
}

static void SV_WriteEvent( sizebuf_t *msg, int index, float delay, event_args_t *args )
{
	int d = (int)(delay * 100.0f + 0.5f);

	if (d > 32767)
		d = 32767;

	MSG_WriteByte(msg, svc_hldc_event);
	MSG_WriteByte(msg, HLDC_EV_FIRE);
	MSG_WriteShort(msg, index);
	MSG_WriteShort(msg, d);
	MSG_WriteByte(msg, args->flags);
	MSG_WriteShort(msg, args->entindex);
	MSG_WriteFloat(msg, args->origin[0]);
	MSG_WriteFloat(msg, args->origin[1]);
	MSG_WriteFloat(msg, args->origin[2]);
	MSG_WriteFloat(msg, args->angles[0]);
	MSG_WriteFloat(msg, args->angles[1]);
	MSG_WriteFloat(msg, args->angles[2]);
	MSG_WriteFloat(msg, args->velocity[0]);
	MSG_WriteFloat(msg, args->velocity[1]);
	MSG_WriteFloat(msg, args->velocity[2]);
	MSG_WriteByte(msg, args->ducking);
	MSG_WriteFloat(msg, args->fparam1);
	MSG_WriteFloat(msg, args->fparam2);
	MSG_WriteLong(msg, args->iparam1);
	MSG_WriteLong(msg, args->iparam2);
	MSG_WriteByte(msg, args->bparam1 ? 1 : 0);
	MSG_WriteByte(msg, args->bparam2 ? 1 : 0);
}

void PF_playback_event_I( int flags, const edict_t *pInvoker, unsigned short eventindex, float delay,
	float *origin, float *angles, float fparam1, float fparam2, int iparam1, int iparam2, int bparam1, int bparam2 )
{
	event_args_t	args;
	vec3_t			point;
	client_t		*cl;
	int				i, leaf, invoker;
	sizebuf_t		*buf;

	if (flags & FEV_CLIENT)
		return;
	if (eventindex < 1 || eventindex >= HLDC_MAX_EVENTS || !sv_event_names[eventindex])
		return;

	memset(&args, 0, sizeof(args));
	invoker = -1;
	VectorClear(point);

	if (origin && (origin[0] || origin[1] || origin[2]))
	{
		args.flags |= FEVENT_ORIGIN;
		VectorCopy(origin, args.origin);
	}
	if (angles && (angles[0] || angles[1] || angles[2]))
	{
		args.flags |= FEVENT_ANGLES;
		VectorCopy(angles, args.angles);
	}

	if (pInvoker && !pInvoker->free)
	{
		invoker = NUM_FOR_EDICT((edict_t *)pInvoker);
		args.entindex = invoker;
		args.ducking = (pInvoker->v.flags & FL_DUCKING) ? 1 : 0;
		VectorAdd(pInvoker->v.origin, pInvoker->v.view_ofs, point);
		if (!(args.flags & FEVENT_ORIGIN))
			VectorCopy(pInvoker->v.origin, args.origin);
		if (!(args.flags & FEVENT_ANGLES))
			VectorCopy(pInvoker->v.angles, args.angles);
		VectorCopy(pInvoker->v.velocity, args.velocity);
	}
	else
	{
		VectorCopy(args.origin, point);
	}

	if (!(flags & FEV_GLOBAL) && !point[0] && !point[1] && !point[2])
	{
		Con_DPrintf("%s: non-global event without origin ignored\n", sv_event_names[eventindex]);
		return;
	}

	if ((flags & FEV_HOSTONLY) && (invoker < 1 || invoker > svs.maxclients))
		flags &= ~FEV_HOSTONLY;		/* invoker is not a player: treat as normal */

	args.fparam1 = fparam1;
	args.fparam2 = fparam2;
	args.iparam1 = iparam1;
	args.iparam2 = iparam2;
	args.bparam1 = bparam1;
	args.bparam2 = bparam2;
	if (delay < 0.0f)
		delay = 0.0f;

	leaf = SV_PointLeafnum(point);

	for (i = 0, cl = svs.clients; i < svs.maxclients; i++, cl++)
	{
		if (!cl->active || !cl->spawned || cl->fakeclient || !cl->edict)
			continue;
		if ((flags & FEV_HOSTONLY) && NUM_FOR_EDICT(cl->edict) != invoker)
			continue;
		if (!(flags & FEV_GLOBAL) && !SV_ValidClientMulticast(cl, leaf, MSG_FL_PAS))
			continue;

		buf = (flags & FEV_RELIABLE) ? &cl->netchan.message : &cl->datagram;
		SV_WriteEvent(buf, eventindex, delay, &args);
	}
}

/* ---------------------------------------------------------------- client */

typedef struct
{
	char				name[MAX_QPATH];
	hldc_eventhook_t	func;
} hldc_hook_t;

typedef struct
{
	int				index;			/* 0 = free slot */
	int				reliable;
	float			fire_time;
	event_args_t	args;
} hldc_queued_t;

static char				cl_event_names[HLDC_MAX_EVENTS][MAX_QPATH];
static hldc_hook_t		cl_hooks[HLDC_MAX_HOOKS];
static int				cl_numhooks;
static hldc_queued_t	cl_queue[HLDC_EVENT_QUEUE];

/* Client game code (EV_HookEvents) registers one function per event script name. */
void CL_HookEvent( char *name, hldc_eventhook_t func )
{
	int i;

	if (!name || !name[0] || !func)
		return;

	for (i = 0; i < cl_numhooks; i++)
	{
		if (!Q_strcasecmp(cl_hooks[i].name, name))
		{
			cl_hooks[i].func = func;	/* re-hooking replaces, as on PC */
			return;
		}
	}

	if (cl_numhooks == HLDC_MAX_HOOKS)
	{
		Con_Printf("CL_HookEvent: too many hooks, %s ignored\n", name);
		return;
	}

	Q_strncpy(cl_hooks[cl_numhooks].name, name, MAX_QPATH - 1);
	cl_hooks[cl_numhooks].func = func;
	cl_numhooks++;
}

/* New server: forget the index table and anything still queued. Hooks stay (client code owns them). */
void CL_ClearEvents( void )
{
	memset(cl_event_names, 0, sizeof(cl_event_names));
	memset(cl_queue, 0, sizeof(cl_queue));
}

static void CL_QueueEvent( int index, int reliable, float delay, event_args_t *args )
{
	hldc_queued_t	*slot = NULL;
	int				i;

	for (i = 0; i < HLDC_EVENT_QUEUE; i++)
	{
		if (!cl_queue[i].index)
		{
			slot = &cl_queue[i];
			break;
		}
	}

	if (!slot && reliable)
	{
		/* full: a reliable event displaces an unreliable one */
		for (i = 0; i < HLDC_EVENT_QUEUE; i++)
		{
			if (!cl_queue[i].reliable)
			{
				slot = &cl_queue[i];
				break;
			}
		}
	}

	if (!slot)
		return;		/* unreliable events may be dropped, as on PC */

	slot->index = index;
	slot->reliable = reliable;
	slot->fire_time = delay > 0.0f ? (float)(cl.time + delay) : 0.0f;
	slot->args = *args;
}

void CL_ParseHLDCEvent( void )
{
	event_args_t	args;
	int				kind, index, delay;

	kind = MSG_ReadByte();

	if (kind == HLDC_EV_NAME)
	{
		index = MSG_ReadByte();
		Q_strncpy(cl_event_names[index], MSG_ReadString(), MAX_QPATH - 1);
		return;
	}

	memset(&args, 0, sizeof(args));
	index = MSG_ReadShort();
	delay = MSG_ReadShort();
	args.flags = MSG_ReadByte();
	args.entindex = MSG_ReadShort();
	args.origin[0] = MSG_ReadFloat();
	args.origin[1] = MSG_ReadFloat();
	args.origin[2] = MSG_ReadFloat();
	args.angles[0] = MSG_ReadFloat();
	args.angles[1] = MSG_ReadFloat();
	args.angles[2] = MSG_ReadFloat();
	args.velocity[0] = MSG_ReadFloat();
	args.velocity[1] = MSG_ReadFloat();
	args.velocity[2] = MSG_ReadFloat();
	args.ducking = MSG_ReadByte();
	args.fparam1 = MSG_ReadFloat();
	args.fparam2 = MSG_ReadFloat();
	args.iparam1 = MSG_ReadLong();
	args.iparam2 = MSG_ReadLong();
	args.bparam1 = MSG_ReadByte();
	args.bparam2 = MSG_ReadByte();

	if (index < 1 || index >= HLDC_MAX_EVENTS)
		return;

	CL_QueueEvent(index, 1, delay / 100.0f, &args);
}

/* Client-side precache: the server already sent the index table, so this is a lookup by name. */
unsigned short CL_PrecacheEventLocal( int type, const char *psz )
{
	int i;

	for (i = 1; i < HLDC_MAX_EVENTS; i++)
	{
		if (cl_event_names[i][0] && !Q_strcasecmp(cl_event_names[i], (char *)psz))
			return (unsigned short)i;
	}
	return 0;
}

/* Client-originated playback (shared weapon code running on the client) fires locally only. */
void CL_PlaybackEventLocal( int flags, const edict_t *pInvoker, unsigned short eventindex, float delay,
	float *origin, float *angles, float fparam1, float fparam2, int iparam1, int iparam2, int bparam1, int bparam2 )
{
	event_args_t args;

	if (eventindex < 1 || eventindex >= HLDC_MAX_EVENTS || !cl_event_names[eventindex][0])
		return;

	memset(&args, 0, sizeof(args));
	args.entindex = cl.playernum + 1;
	if (origin)
	{
		args.flags |= FEVENT_ORIGIN;
		VectorCopy(origin, args.origin);
	}
	if (angles)
	{
		args.flags |= FEVENT_ANGLES;
		VectorCopy(angles, args.angles);
	}
	args.fparam1 = fparam1;
	args.fparam2 = fparam2;
	args.iparam1 = iparam1;
	args.iparam2 = iparam2;
	args.bparam1 = bparam1;
	args.bparam2 = bparam2;
	CL_QueueEvent(eventindex, (flags & FEV_RELIABLE) != 0, delay > 0.0f ? delay : 0.0f, &args);
}

/* ---------------------------------------------------------------- client event_api (SDK event_api.h v1)
 * What SDK 2.x client event code calls. Built on the engine's own client prediction (pmove physents,
 * CL_SetSolidPlayers), sound and BSP code. */

#include "event_api.h"
#include "pmove.h"

extern msurface_t *SurfaceAtPoint( model_t *pModel, mnode_t *node, vec_t *start, vec_t *end );

static int	ev_saved_numphysent = -1;
static int	ev_saved_usehull;

static void EV_PlaySound( int ent, float *origin, int channel, const char *sample, float volume, float attenuation, int fFlags, int pitch )
{
	sfx_t	*sfx;
	vec3_t	org;

	if (!sample || !sample[0])
		return;
	sfx = S_FindName((char *)sample);
	if (!sfx)
		return;
	if (origin)
	{
		VectorCopy(origin, org);
	}
	else if (ent >= 0 && ent < MAX_EDICTS)
	{
		VectorCopy(cl_entities[ent].origin, org);
	}
	else
	{
		VectorClear(org);
	}
	S_StartDynamicSound(ent, channel, sfx, org, volume, attenuation, fFlags, pitch);
}

/* The DC mixer stops by entity+channel; the sample name only disambiguates on PC, where one channel can
 * hold one sound anyway, so stopping the channel is the same result. */
static void EV_StopSound( int ent, int channel, const char *sample )
{
	S_StopSound(ent, channel);
}

static void EV_StopAllSounds( int entnum, int entchannel )
{
	S_StopSound(entnum, entchannel);
}

static int EV_FindModelIndex( const char *pmodel )
{
	int i;

	if (!pmodel)
		return 0;
	for (i = 1; i < MAX_MODELS && cl.model_precache[i]; i++)
	{
		if (!Q_strcasecmp(cl.model_precache[i]->name, (char *)pmodel))
			return i;
	}
	return 0;
}

/* SDK convention: playernum = entity index - 1. */
static int EV_IsLocal( int playernum )
{
	return playernum == cl.playernum;
}

static player_state_t *EV_LocalState( void )
{
	return &cl.frames[cls.netchan.outgoing_sequence & cl_update_mask].playerstate[cl.playernum];
}

static int EV_LocalPlayerDucking( void )
{
	return EV_LocalState()->usehull == 1;
}

static void EV_LocalPlayerViewheight( float *viewheight )
{
	viewheight[0] = 0.0f;
	viewheight[1] = 0.0f;
	viewheight[2] = cl.viewheight;
}

static void EV_LocalPlayerBounds( int hull, float *mins, float *maxs )
{
	if (hull < 0 || hull > 2)
		hull = 0;	/* the DC player has three hulls: standing, ducked, point */
	VectorCopy(player_mins[hull], mins);
	VectorCopy(player_maxs[hull], maxs);
}

static int EV_IndexFromTrace( struct pmtrace_s *tr )
{
	if (!tr || tr->ent < 0 || tr->ent >= pmove.numphysent)
		return 0;
	return pmove.physents[tr->ent].info;
}

static struct physent_s *EV_GetPhysent( int idx )
{
	if (idx < 0 || idx >= pmove.numphysent)
		return NULL;
	return &pmove.physents[idx];
}

/* The DC engine always includes the local client in its player list; the flag is accepted for the API. */
static void EV_SetUpPlayerPrediction( int dopred, int bIncludeLocalClient )
{
	CL_SetUpPlayerPrediction(dopred ? TRUE : FALSE);
}

/* Push/Pop bracket EV_SetSolidPlayers + traces: players are appended after the world physents, so
 * restoring the count and hull is the whole state that has to come back. */
static void EV_PushPMStates( void )
{
	ev_saved_numphysent = pmove.numphysent;
	ev_saved_usehull = pmove.usehull;
}

static void EV_PopPMStates( void )
{
	if (ev_saved_numphysent < 0)
		return;
	pmove.numphysent = ev_saved_numphysent;
	pmove.usehull = ev_saved_usehull;
	ev_saved_numphysent = -1;
}

static void EV_SetSolidPlayers( int playernum )
{
	CL_SetSolidPlayers(playernum);
}

static void EV_SetTraceHull( int hull )
{
	pmove.usehull = hull;
}

/* Ignored physents are moved out of the world for the length of the trace and then put back,
 * so indices in the result stay valid. */
#define EV_FAR	99999.0f

static void EV_PlayerTraceIgnoring( float *start, float *end, int traceFlags, int ignore_pe,
	int (*pfnIgnore)( struct physent_s *pe ), struct pmtrace_s *tr )
{
	static vec3_t	saved[MAX_PHYSENTS];
	static byte		moved[MAX_PHYSENTS];
	int				i;

	for (i = 0; i < pmove.numphysent; i++)
	{
		moved[i] = (i == ignore_pe) || (pfnIgnore && pfnIgnore(&pmove.physents[i]));
		if (moved[i])
		{
			VectorCopy(pmove.physents[i].origin, saved[i]);
			pmove.physents[i].origin[0] = pmove.physents[i].origin[1] = pmove.physents[i].origin[2] = EV_FAR;
		}
	}

	*tr = PM_PlayerMove(start, end, traceFlags);

	for (i = 0; i < pmove.numphysent; i++)
	{
		if (moved[i])
			VectorCopy(saved[i], pmove.physents[i].origin);
	}
}

static void EV_PlayerTrace( float *start, float *end, int traceFlags, int ignore_pe, struct pmtrace_s *tr )
{
	EV_PlayerTraceIgnoring(start, end, traceFlags, ignore_pe, NULL, tr);
}

static void EV_PlayerTraceExt( float *start, float *end, int traceFlags, int (*pfnIgnore)( struct physent_s *pe ), struct pmtrace_s *tr )
{
	EV_PlayerTraceIgnoring(start, end, traceFlags, -1, pfnIgnore, tr);
}

/* Same as svc_weaponanim: restart the view model on this sequence and body. */
static void EV_WeaponAnimation( int sequence, int body )
{
	cl.weaponstarttime = 0.0f;
	cl.weaponsequence = sequence;
	cl.viewent.baseline.body = body;
}

/* The surface a ray hits on brush physent 'ground' (0 = world), in that model's space like TraceTexture. */
static msurface_t *EV_SurfaceAt( int ground, float *vstart, float *vend )
{
	physent_t	*pe;
	vec3_t		start, end, forward, right, up, temp;

	if (ground < 0 || ground >= pmove.numphysent)
		return NULL;
	pe = &pmove.physents[ground];
	if (!pe->model || pe->model->type != mod_brush)
		return NULL;

	VectorSubtract(vstart, pe->origin, start);
	VectorSubtract(vend, pe->origin, end);
	if (pe->angles[0] || pe->angles[1] || pe->angles[2])
	{
		AngleVectors(pe->angles, forward, right, up);
		VectorCopy(start, temp);
		start[0] = DotProduct(forward, temp);
		start[1] = -DotProduct(right, temp);
		start[2] = DotProduct(up, temp);
		VectorCopy(end, temp);
		end[0] = DotProduct(forward, temp);
		end[1] = -DotProduct(right, temp);
		end[2] = DotProduct(up, temp);
	}
	return SurfaceAtPoint(pe->model, pe->model->nodes + pe->model->hulls[0].firstclipnode, start, end);
}

static const char *EV_TraceTexture( int ground, float *vstart, float *vend )
{
	msurface_t *surf = EV_SurfaceAt(ground, vstart, vend);

	if (!surf || !surf->texinfo || !surf->texinfo->texture)
		return NULL;
	return surf->texinfo->texture->name;
}

static struct msurface_s *EV_TraceSurface( int ground, float *vstart, float *vend )
{
	return EV_SurfaceAt(ground, vstart, vend);
}

/* Drop queued events of one entity, optionally only one event name. */
static void EV_KillEvents( int entnum, const char *eventname )
{
	int i;

	for (i = 0; i < HLDC_EVENT_QUEUE; i++)
	{
		if (cl_queue[i].index && cl_queue[i].args.entindex == entnum
			&& (!eventname || !Q_strcasecmp(cl_event_names[cl_queue[i].index], (char *)eventname)))
			cl_queue[i].index = 0;
	}
}

static unsigned short EV_IndexForEvent( const char *name )
{
	return CL_PrecacheEventLocal(0, name);
}

static const char *EV_EventForIndex( unsigned short index )
{
	if (index < 1 || index >= HLDC_MAX_EVENTS || !cl_event_names[index][0])
		return NULL;
	return cl_event_names[index];
}

static const char *EV_SoundForIndex( int index )
{
	if (index < 1 || index >= MAX_SOUNDS || !cl.sound_precache[index])
		return NULL;
	return cl.sound_precache[index]->name;
}

event_api_t hldc_event_api =
{
	EVENT_API_VERSION,
	EV_PlaySound,
	EV_StopSound,
	EV_FindModelIndex,
	EV_IsLocal,
	EV_LocalPlayerDucking,
	EV_LocalPlayerViewheight,
	EV_LocalPlayerBounds,
	EV_IndexFromTrace,
	EV_GetPhysent,
	EV_SetUpPlayerPrediction,
	EV_PushPMStates,
	EV_PopPMStates,
	EV_SetSolidPlayers,
	EV_SetTraceHull,
	EV_PlayerTrace,
	EV_WeaponAnimation,
	CL_PrecacheEventLocal,
	CL_PlaybackEventLocal,
	EV_TraceTexture,
	EV_StopAllSounds,
	EV_KillEvents,
	EV_IndexForEvent,
	EV_EventForIndex,
	EV_PlayerTraceExt,
	EV_SoundForIndex,
	EV_TraceSurface,
};

/* Once per client frame, after the server messages of this frame are parsed. */
void CL_FireEvents( void )
{
	hldc_queued_t	*ev;
	int				i, h;

	for (i = 0, ev = cl_queue; i < HLDC_EVENT_QUEUE; i++, ev++)
	{
		if (!ev->index || (ev->fire_time && ev->fire_time > cl.time))
			continue;

		for (h = 0; h < cl_numhooks; h++)
		{
			if (!Q_strcasecmp(cl_hooks[h].name, cl_event_names[ev->index]))
			{
				cl_hooks[h].func(&ev->args);
				break;
			}
		}

		if (h == cl_numhooks)
			Con_DPrintf("CL_FireEvents: no client hook for event %s\n", cl_event_names[ev->index]);

		ev->index = 0;
	}
}

#include "hldc_svapi.c"
