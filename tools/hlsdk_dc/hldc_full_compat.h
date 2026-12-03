/* hldc_full_compat.h -- force-included into SDK 2.x server code (HLDC_FULLGAME builds).
 * The Windows CE 2.11 C library lacks a few standard names; the Dreamcast engine already provides
 * shims for them (src/util/dreamcast_crt.h, implemented in the engine). */
#ifndef HLDC_FULL_COMPAT_H
#define HLDC_FULL_COMPAT_H

#include "../../src/util/dreamcast_crt.h"

#ifdef __cplusplus
extern "C" {
#endif
long strtol( const char *s, char **end, int base );		/* in the WinCE C runtime, not declared by its stdlib.h */
#ifdef __cplusplus
}
#endif

#ifdef __cplusplus
/* Standard for-loop scoping: this compiler leaks for-init variables into the enclosing block (pre-standard
 * Microsoft rule), which newer code relies on not happening. The usual workaround for that compiler family. */
#define for	if ( 0 ) ; else for

/* Save/restore member-function registration for generated HLDC_SR_* registrars (single-inheritance ABI). */
extern "C" void Sys_RegisterExport( const char *pName, unsigned int function );
#define HLDC_SR_REGISTER( name, cls, fn ) \
	{ union { void (cls::*mfp)(); unsigned int addr; } _u; _u.addr = 0; \
	  _u.mfp = (void (cls::*)())&cls::fn; \
	  Sys_RegisterExport( name, _u.addr ); }
#endif

#define strnicmp	_strnicmp
#define isalnum( c )	( isalpha( c ) || isdigit( c ) )

#endif
