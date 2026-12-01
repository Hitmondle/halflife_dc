#ifndef HLDC_PROF_H
#define HLDC_PROF_H

/* Load-time zones: inclusive time (disc I/O included) spent in each phase. */
#define PZ_WORLD	0	/* world BSP, loaded a lump at a time */
#define PZ_MODEL	1	/* sprite / studio / brush model loaders, incl. streamed studio models */
#define PZ_ENTS		2	/* entity spawn from the BSP entity lump */
#define PZ_SOUND	3	/* wav read + hardware buffer setup */
#define PZ_ZIP		4	/* save / transition (de)compression */
#define PZ_COUNT	5

#if HLDC_PROFILE
#ifdef __cplusplus
extern "C" {
#endif
void Prof_LoadBegin( const char *map );
void Prof_LoadEnd( void );
void Prof_FrameMark( void );
void Prof_Draw( void );
BOOL Prof_ReadFile( HANDLE h, LPVOID buf, DWORD n, LPDWORD got, LPOVERLAPPED ov );
void Prof_ConsoleText( const char *msg );
void Prof_ZoneEnter( void );
void Prof_ZoneLeave( int zone );
int Prof_ZoneLeaveV( int zone, int value );
#ifdef __cplusplus
}
#endif
/* Wrap a call on its existing line: Gold builds must keep every __LINE__ (it reaches the code). */
#define PROF_ZONE( z, call )	( Prof_ZoneEnter(), (call), Prof_ZoneLeave( z ) )
#define PROF_ZONEV( z, call )	( Prof_ZoneEnter(), Prof_ZoneLeaveV( (z), (int)(call) ) )
#endif	/* the Gold no-op PROF_ZONE / PROF_ZONEV live in quakedef.h */

#endif /* HLDC_PROF_H */
