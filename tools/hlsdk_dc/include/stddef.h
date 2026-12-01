/* hlsdk_dc: the Windows CE 2.11 SDK has no <stddef.h>; standard definitions for SDK 2.x mod code. */
#ifndef HLDC_STDDEF_H
#define HLDC_STDDEF_H

#include <stdlib.h>		/* size_t, NULL */

#ifndef _PTRDIFF_T_DEFINED
typedef int ptrdiff_t;
#define _PTRDIFF_T_DEFINED
#endif

#ifndef offsetof
#define offsetof( s, m )	( (size_t)&( ( (s *)0 )->m ) )
#endif

#endif
