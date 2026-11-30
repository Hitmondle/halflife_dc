/* hlsdk_dc: the Windows CE 2.11 SDK has no <assert.h>. Standard behaviour: nothing under NDEBUG (release),
 * otherwise a failed assertion stops the game with the expression and location. Re-includable, as required. */
#undef assert

#ifdef NDEBUG
#define assert( e )	( (void)0 )
#else
#ifdef __cplusplus
extern "C" void Sys_Error( char *error, ... );
#else
void Sys_Error( char *error, ... );
#endif
#define assert( e )	( ( e ) ? (void)0 : Sys_Error( "assert failed: %s (%s:%d)\n", #e, __FILE__, __LINE__ ) )
#endif
