#ifndef HLDC_PROF_H
#define HLDC_PROF_H

/* Load-time zones: inclusive time (disc I/O included) spent in each phase. */
#define PZ_WORLD	0	/* world BSP, loaded a lump at a time */
#define PZ_MODEL	1	/* sprite / studio / brush model loaders, incl. streamed studio models */
#define PZ_ENTS		2	/* entity spawn from the BSP entity lump */
#define PZ_SOUND	3	/* wav read + hardware buffer setup */
#define PZ_ZIP		4	/* save / transition (de)compression */
#define PZ_COUNT	5

/* Render accumulator flush causes (Kalisto K5/K7/K8/K10 telemetry). */
#define PRF_OTHER	0	/* explicit DCV_Flush / DCV_FlushInline */
#define PRF_STATE	1	/* render state / texture stage state change */
#define PRF_MATRIX	2	/* transform / viewport / depth-range change */
#define PRF_TEX		3	/* texture bind (GL_BindStage) */
#define PRF_CAP		4	/* accumulator FLUSH_THRESHOLD capacity flush */
#define PRF_STUDIO	5	/* studio SubmitBatchCopy / SubmitBatchGuarded */
#define PRF_COUNT	6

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
void Prof_AccumAlign( const void *verts, const void *idx, const void *m0, const void *m1 );
void Prof_FlushCause( int cause );
void Prof_Dip( int cause, int verts, int indices, unsigned int flags );
#ifdef __cplusplus
}
#endif
/* Wrap a call on its existing line: Gold builds must keep every __LINE__ (it reaches the code). */
#define PROF_ZONE( z, call )				( Prof_ZoneEnter(), (call), Prof_ZoneLeave( z ) )
#define PROF_ZONEV( z, call )				( Prof_ZoneEnter(), Prof_ZoneLeaveV( (z), (int)(call) ) )
#define PROF_ACCUM_ALIGN( v, i, m0, m1 )	Prof_AccumAlign( (v), (i), (m0), (m1) );
#define PROF_FLUSH_CALL( c, call )			( Prof_FlushCause( (c) ), (call) )
#define PROF_DIP( c, v, i, f )				Prof_Dip( (c), (v), (i), (unsigned int)(f) );
#endif	/* the Gold no-op PROF_* macros live in quakedef.h */

#endif /* HLDC_PROF_H */
