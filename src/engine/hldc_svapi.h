/* hldc_svapi.h -- GoldSrc SDK 2.x server enginefuncs & NEW_DLL_FUNCTIONS (HLDC_MODS builds only). */
#ifndef HLDC_SVAPI_H
#define HLDC_SVAPI_H

#if HLDC_MODS

struct edict_s;
struct cvar_s;
struct NEW_DLL_FUNCTIONS_s;

#ifndef GROUP_OP_AND
#define GROUP_OP_AND	0
#define GROUP_OP_NAND	1
#endif

#ifdef __cplusplus
extern "C" {
#endif

/* NEW_DLL_FUNCTIONS registration and engine dispatch hooks */
void		HLDC_RegisterNewDLLFunctions( const struct NEW_DLL_FUNCTIONS_s *pTable );
void		HLDC_OnFreeEntPrivateData( struct edict_s *pEnt );
void		HLDC_GameShutdown( void );
int			HLDC_ShouldCollide( struct edict_s *pentTouched, struct edict_s *pentOther );

/* Collision group mask (entvars_t.groupinfo / PF_SetGroupMask) */
void		PF_SetGroupMask( int mask, int op );
void		HLDC_ResetGroupMask( void );
int			HLDC_CheckGroupMask( const struct edict_s *ent );

/* Single-player SDK 2.x enginefuncs_t helpers */
void		PF_AddServerCommand( char *cmd_name, void (*function)(void) );
int			PF_CheckParm( char *parm, char **ppnext );
int			PF_GetFileSize( char *filename );
void		PF_Cvar_DirectSet( struct cvar_s *var, char *value );
const char *PF_GetPlayerAuthId( struct edict_s *e );
unsigned char *PF_SetFatPVS( float *org );
unsigned char *PF_SetFatPAS( float *org );
int			PF_CheckVisibility( const struct edict_s *entity, unsigned char *pset );

#ifdef __cplusplus
}
#endif

#endif /* HLDC_MODS */

#endif /* HLDC_SVAPI_H */
