/* hlsdk_compat.h -- helpers newer Half-Life SDKs (hlsdk-portable) use that the 2001 Dreamcast SDK lacks.
 * Force-included (/FI) into the game projects of mod builds only; the Gold 2001 build never sees it. */
#ifndef HLDC_HLSDK_COMPAT_H
#define HLDC_HLSDK_COMPAT_H

#ifndef Q_min
#define Q_min( a, b )	( ( ( a ) < ( b ) ) ? ( a ) : ( b ) )
#endif
#ifndef Q_max
#define Q_max( a, b )	( ( ( a ) > ( b ) ) ? ( a ) : ( b ) )
#endif

#ifdef __cplusplus
class CBeam;		/* newer weapons.h uses these before including effects.h / weapons code */
class CLaserSpot;
#endif

#endif
