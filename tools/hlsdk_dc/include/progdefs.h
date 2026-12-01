/* hlsdk_dc shim: SDK 2.x game code sees the Dreamcast engine's own globalvars_t / entvars_t
 * (mod builds append the SDK 2.x entvars fields under HLDC_MODS). Searched before the SDK's engine/. */
#include "../../../src/engine/progdefs.h"
