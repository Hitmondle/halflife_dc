/* hlsdk_dc: the Windows CE 2.11 SDK has no <time.h>. time_t comes from its <stdlib.h>; time()/localtime()/
 * struct tm from the Dreamcast engine's CRT shims (dreamcast_crt.h, force-included). */
#ifndef HLDC_TIME_H
#define HLDC_TIME_H

#include <stdlib.h>

#endif
