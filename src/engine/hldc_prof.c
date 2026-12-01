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
static char		s_line4[96];

/* disc I/O accounting (ReadFile wrapper used by sys_dc.c) */
static int		s_ioCalls, s_ioBytes;
static __int64	s_ioTicks;
static int		s_ldCalls, s_ldBytes;	/* totals during the current load */
static __int64	s_ldTicks;

/* load-phase zones (hldc_prof.h); inclusive: entity spawn also contains the precaches it triggers */
#define PROF_ZONE_DEPTH	8
static __int64	s_zoneStart[PROF_ZONE_DEPTH];
static int		s_zoneDepth;
static __int64	s_zoneLoad[PZ_COUNT];	/* during the current load */
static __int64	s_zoneFrame[PZ_COUNT];	/* during the current frame */
static char		s_line5[96];
static char		s_line6[96];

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

BOOL Prof_ReadFile( HANDLE h, LPVOID buf, DWORD n, LPDWORD got, LPOVERLAPPED ov )
{
	__int64	t = Prof_Now();
	BOOL	ok = ReadFile(h, buf, n, got, ov);

	t = Prof_Now() - t;
	s_ioCalls++;
	s_ioBytes += n;
	s_ioTicks += t;
	if (s_loadStart)
	{
		s_ldCalls++;
		s_ldBytes += n;
		s_ldTicks += t;
	}
	return ok;
}

void Prof_ZoneEnter( void )
{
	if (s_zoneDepth < PROF_ZONE_DEPTH)
		s_zoneStart[s_zoneDepth] = Prof_Now();
	s_zoneDepth++;
}

void Prof_ZoneLeave( int zone )
{
	__int64	t;

	if (--s_zoneDepth >= PROF_ZONE_DEPTH)
		return;		/* deeper than tracked: dropped, but the stack stays balanced */
	t = Prof_Now() - s_zoneStart[s_zoneDepth];
	s_zoneFrame[zone] += t;
	if (s_loadStart)
		s_zoneLoad[zone] += t;
}

int Prof_ZoneLeaveV( int zone, int value )
{
	Prof_ZoneLeave(zone);
	return value;
}

/* "world W model M ents E snd S zip Z ms" */
static void Prof_ZoneText( char *out, const char *label, const __int64 *z )
{
	sprintf(out, "%s world %d model %d ents %d snd %d zip %d ms", label,
		Prof_Micro(z[PZ_WORLD]) / 1000, Prof_Micro(z[PZ_MODEL]) / 1000, Prof_Micro(z[PZ_ENTS]) / 1000,
		Prof_Micro(z[PZ_SOUND]) / 1000, Prof_Micro(z[PZ_ZIP]) / 1000);
}

void Prof_LoadBegin( const char *map )
{
	/* keep this frame's zones: a changelevel compresses the outgoing save just before the spawn */
	memcpy(s_zoneLoad, s_zoneFrame, sizeof(s_zoneLoad));
	s_ldCalls = s_ldBytes = 0;
	s_ldTicks = 0;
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
	{
		int io = Prof_Micro(s_ldTicks);
		sprintf(s_line3, "LOAD %s %d.%02d s  io %d.%02d s  %d reads %d KB", s_loadMap,
			dt / 1000000, (dt % 1000000) / 10000, io / 1000000, (io % 1000000) / 10000,
			s_ldCalls, s_ldBytes >> 10);
	}
	Prof_ZoneText(s_line5, "  in", s_zoneLoad);
	memset(s_zoneFrame, 0, sizeof(s_zoneFrame));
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
		{
			s_spikes++;
			sprintf(s_line4, "last spike %d ms: io %d ms, %d reads %d KB",
				dt / 1000, Prof_Micro(s_ioTicks) / 1000, s_ioCalls, s_ioBytes >> 10);
			Prof_ZoneText(s_line6, "  spike", s_zoneFrame);
		}
		if (dt > s_worst)
			s_worst = dt;
		if ((++s_frames % PROF_REFRESH) == 0)
			Prof_Recompute();
	}
	s_last = now;
	s_ioCalls = s_ioBytes = 0;
	s_ioTicks = 0;
	memset(s_zoneFrame, 0, sizeof(s_zoneFrame));
}

/* Last console lines, shown on screen because the Dreamcast build has no console view. */
#define CON_LINES	8
#define CON_COLS	72
static char	s_con[CON_LINES][CON_COLS];
static int	s_conHead, s_conCol;

void Prof_ConsoleText( const char *msg )
{
	for (; *msg; msg++)
	{
		if (*msg == '\n' || s_conCol >= CON_COLS - 1)
		{
			s_conHead = (s_conHead + 1) % CON_LINES;
			s_conCol = 0;
			s_con[s_conHead][0] = 0;
			if (*msg == '\n')
				continue;
		}
		if ((unsigned char)*msg >= ' ')
		{
			s_con[s_conHead][s_conCol++] = *msg;
			s_con[s_conHead][s_conCol] = 0;
		}
	}
}

void Prof_Draw( void )
{
	int	i;

	DCV_TexState_Blend();
	DCV_SetHudDepth(6.5f);
	for (i = 1; i <= CON_LINES; i++)
		Text_DrawString(0.5f, 0.5f, s_con[(s_conHead + i) % CON_LINES], 40, 330 + i * 12, 200, 200, 200);
	if (s_line1[0])
		Text_DrawString(0.5f, 0.5f, s_line1, 40, 30, 255, 255, 0);
	if (s_line2[0])
		Text_DrawString(0.5f, 0.5f, s_line2, 40, 42, 255, 255, 0);
	if (s_line3[0])
		Text_DrawString(0.5f, 0.5f, s_line3, 40, 54, 0, 255, 255);
	if (s_line4[0])
		Text_DrawString(0.5f, 0.5f, s_line4, 40, 66, 255, 128, 128);
	if (s_line5[0])
		Text_DrawString(0.5f, 0.5f, s_line5, 40, 78, 0, 255, 255);
	if (s_line6[0])
		Text_DrawString(0.5f, 0.5f, s_line6, 40, 90, 255, 128, 128);
}

#endif /* HLDC_PROFILE */
