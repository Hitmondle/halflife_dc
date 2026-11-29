/*
 * hldc_prof.c -- Gold 2001 profiling overlay (HLDC_PROFILE builds only).
 *
 * Frame interval = time between successive page flips, from the SH-4 performance
 * counter (QueryPerformanceCounter), not the millisecond GetTickCount clock the
 * game uses. Map load = SV_SpawnServer entry to the end of the client signon
 * (cls.signon reaching SIGNONS, when the loading plaque is cleared).
 * Results are drawn with the HUD font so emulator screenshots can be read back.
 */

#include "quakedef.h"
#include "hldc_prof.h"

#if HLDC_PROFILE

#include "text_draw.h"
#include "dc_accum.h"

void DCV_TexState_Blend( void );

#define PROF_RING		128		/* frames kept for the rolling statistics */
#define PROF_REFRESH	32		/* recompute the text every N frames */
#define PROF_SPIKE_US	50000	/* a frame longer than this counts as a spike */

static __int64	s_freq;
static __int64	s_last;
static int		s_ring[PROF_RING];	/* frame intervals in microseconds */
static int		s_count;
static int		s_frames;
static int		s_spikes;		/* since the last map load */
static int		s_worst;		/* since the last map load */
static char		s_line1[96];
static char		s_line2[96];
static char		s_line3[96];

static __int64	s_loadStart;
static char		s_loadMap[32];

static __int64 Prof_Now( void )
{
	LARGE_INTEGER t;
	QueryPerformanceCounter(&t);
	return t.QuadPart;
}

static int Prof_Micro( __int64 ticks )
{
	if (!s_freq)
	{
		LARGE_INTEGER f;
		QueryPerformanceFrequency(&f);
		s_freq = f.QuadPart ? f.QuadPart : 1;
	}
	return (int)((ticks * 1000000) / s_freq);
}

void Prof_LoadBegin( const char *map )
{
	s_loadStart = Prof_Now();
	strncpy(s_loadMap, map ? map : "?", sizeof(s_loadMap) - 1);
	s_loadMap[sizeof(s_loadMap) - 1] = 0;
}

/* Client finished the signon sequence: the map is playable. */
void Prof_LoadEnd( void )
{
	__int64	now = Prof_Now();
	int		dt;

	if (!s_loadStart)
		return;
	dt = Prof_Micro(now - s_loadStart);
	sprintf(s_line3, "LOAD %s %d.%02d s", s_loadMap, dt / 1000000, (dt % 1000000) / 10000);
	s_loadStart = 0;
	s_last = now;
	s_count = 0;
	s_spikes = 0;
	s_worst = 0;
}

static void Prof_Recompute( void )
{
	int		sorted[PROF_RING];
	int		n = s_count < PROF_RING ? s_count : PROF_RING;
	int		i, j, v, sum = 0;

	if (n == 0)
		return;

	for (i = 0; i < n; i++)
	{
		v = s_ring[i];
		sum += v;
		for (j = i; j > 0 && sorted[j - 1] > v; j--)
			sorted[j] = sorted[j - 1];
		sorted[j] = v;
	}

	sprintf(s_line1, "FT avg %d.%d p95 %d.%d max %d.%d ms",
		(sum / n) / 1000, ((sum / n) % 1000) / 100,
		sorted[(n * 95) / 100] / 1000, (sorted[(n * 95) / 100] % 1000) / 100,
		sorted[n - 1] / 1000, (sorted[n - 1] % 1000) / 100);
	sprintf(s_line2, "FPS %d  spikes>50ms %d  worst %d ms",
		sum ? (int)((__int64)n * 1000000 / sum) : 0, s_spikes, s_worst / 1000);
}

void Prof_FrameMark( void )
{
	__int64	now = Prof_Now();
	int		dt;

	if (s_loadStart)
	{
		s_last = now;		/* loading-screen flips are not gameplay frames */
		return;
	}

	if (s_last)
	{
		dt = Prof_Micro(now - s_last);
		s_ring[s_count % PROF_RING] = dt;
		s_count++;
		if (dt > PROF_SPIKE_US)
			s_spikes++;
		if (dt > s_worst)
			s_worst = dt;
		if ((++s_frames % PROF_REFRESH) == 0)
			Prof_Recompute();
	}
	s_last = now;
}

void Prof_Draw( void )
{
	DCV_TexState_Blend();
	DCV_SetHudDepth(6.5f);
	if (s_line1[0])
		Text_DrawString(0.5f, 0.5f, s_line1, 40, 30, 255, 255, 0);
	if (s_line2[0])
		Text_DrawString(0.5f, 0.5f, s_line2, 40, 42, 255, 255, 0);
	if (s_line3[0])
		Text_DrawString(0.5f, 0.5f, s_line3, 40, 54, 0, 255, 255);
}

#endif /* HLDC_PROFILE */
