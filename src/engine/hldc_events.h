/* hldc_events.h -- GoldSrc client event protocol (HLDC_MODS builds only). See hldc_events.c. */
#ifndef HLDC_EVENTS_H
#define HLDC_EVENTS_H

#if HLDC_MODS
#define svc_hldc_event		21	/* free in the DC protocol; the PC protocol's reliable-event id */

struct event_args_s;
struct edict_s;
struct sizebuf_s;

#ifdef __cplusplus
extern "C" {
#endif

void			SV_ClearEventPrecache( void );
unsigned short	PF_precache_event_I( int type, char *psz );
void			PF_playback_event_I( int flags, const struct edict_s *pInvoker, unsigned short eventindex, float delay,
					float *origin, float *angles, float fparam1, float fparam2, int iparam1, int iparam2, int bparam1, int bparam2 );
void			SV_WriteEventNames( struct sizebuf_s *msg );

void			CL_HookEvent( char *name, void (*func)( struct event_args_s *args ) );
void			CL_ClearEvents( void );
void			CL_ParseHLDCEvent( void );
void			CL_FireEvents( void );
unsigned short	CL_PrecacheEventLocal( int type, const char *psz );
extern struct event_api_s hldc_event_api;
void			CL_PlaybackEventLocal( int flags, const struct edict_s *pInvoker, unsigned short eventindex, float delay,
					float *origin, float *angles, float fparam1, float fparam2, int iparam1, int iparam2, int bparam1, int bparam2 );

#ifdef __cplusplus
}
#endif
#endif

#endif
