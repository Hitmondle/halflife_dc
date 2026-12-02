/*
 * hldc_glue_crt.c -- C-named pieces an SDK 2.x server needs on the Dreamcast (HLDC_FULLGAME builds).
 * Original code. Standard C behaviour where a standard exists.
 */
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <limits.h>
#include <math.h>

/* ---- C library functions the Windows CE 2.11 runtime does not export */

long strtol( const char *s, char **end, int base )
{
	const char		*p = s;
	unsigned long	acc = 0, limit;
	int				neg = 0, any = 0, d;

	while ( isspace( (unsigned char)*p ) )
		p++;
	if ( *p == '-' || *p == '+' )
		neg = ( *p++ == '-' );
	if ( ( base == 0 || base == 16 ) && p[0] == '0' && ( p[1] == 'x' || p[1] == 'X' )
		&& ( isdigit( (unsigned char)p[2] ) || ( toupper( (unsigned char)p[2] ) >= 'A' && toupper( (unsigned char)p[2] ) <= 'F' ) ) )
	{
		p += 2;
		base = 16;
	}
	else if ( base == 0 )
		base = ( *p == '0' ) ? 8 : 10;
	if ( base < 2 || base > 36 )
	{
		if ( end )
			*end = (char *)s;
		return 0;
	}
	limit = neg ? (unsigned long)LONG_MAX + 1 : (unsigned long)LONG_MAX;
	for ( ;; p++ )
	{
		if ( isdigit( (unsigned char)*p ) )
			d = *p - '0';
		else if ( isalpha( (unsigned char)*p ) )
			d = toupper( (unsigned char)*p ) - 'A' + 10;
		else
			break;
		if ( d >= base )
			break;
		if ( any < 0 || acc > ( limit - d ) / base )
			any = -1;		/* overflow: keep consuming digits, clamp below */
		else
		{
			acc = acc * base + d;
			any = 1;
		}
	}
	if ( end )
		*end = (char *)( any ? p : s );
	if ( any < 0 )
		return neg ? LONG_MIN : LONG_MAX;
	return neg ? -(long)acc : (long)acc;
}

/* BSD strlcpy/strlcat: always NUL-terminate (size > 0), return the length they tried to create. */
size_t strlcpy( char *dst, const char *src, size_t size )
{
	size_t len = strlen( src );

	if ( size )
	{
		size_t n = len < size - 1 ? len : size - 1;
		memcpy( dst, src, n );
		dst[n] = 0;
	}
	return len;
}

size_t strlcat( char *dst, const char *src, size_t size )
{
	size_t dlen = 0;

	while ( dlen < size && dst[dlen] )
		dlen++;
	if ( dlen == size )
		return size + strlen( src );
	return dlen + strlcpy( dst + dlen, src, size - dlen );
}

/* ---- the four pm_math.c functions the shared movement code needs; the rest of pm_math.c would duplicate
 * the engine's own math functions of the same names, so only these are provided. */

int VectorCompare( const float *a, const float *b )
{
	return a[0] == b[0] && a[1] == b[1] && a[2] == b[2];
}

void VectorMA( const float *a, float scale, const float *b, float *out )
{
	out[0] = a[0] + scale * b[0];
	out[1] = a[1] + scale * b[1];
	out[2] = a[2] + scale * b[2];
}

void VectorScale( const float *in, float scale, float *out )
{
	out[0] = in[0] * scale;
	out[1] = in[1] * scale;
	out[2] = in[2] * scale;
}

float Length( const float *v )
{
	return (float)sqrt( v[0] * v[0] + v[1] * v[1] + v[2] * v[2] );
}

/* ---- what the server uses from the SDK's shared movement code (pm_shared.c is not built: the DC engine does
 * its own player movement and never calls the game's PM_Init/PM_Move, so their table slots stop loudly). */

void Sys_Error( char *error, ... );
unsigned char *COM_LoadFile( char *path, int usehunk, int *pLength );
void COM_FreeFile( void *buffer );
int _strnicmp( const char *s1, const char *s2, unsigned int n );

void PM_Init( void *ppmove )
{
	Sys_Error( "PM_Init: the Dreamcast engine runs its own player movement\n" );
}

void PM_Move( void *ppmove, int server )
{
	Sys_Error( "PM_Move: the Dreamcast engine runs its own player movement\n" );
}

/* fgets over a file in memory: up to bufferSize-1 chars, through the next newline, always terminated. */
char *PM_memfgets( unsigned char *pMemFile, int fileSize, int *pFilePos, char *pBuffer, int bufferSize )
{
	int start, end;

	if ( !pMemFile || !pBuffer || !pFilePos || bufferSize < 1 || *pFilePos >= fileSize )
		return NULL;
	start = end = *pFilePos;
	while ( end < fileSize && end - start < bufferSize - 1 )
	{
		if ( pMemFile[end++] == '\n' )
			break;
	}
	memcpy( pBuffer, pMemFile + start, end - start );
	pBuffer[end - start] = 0;
	*pFilePos = end;
	return pBuffer;
}

/* Texture material types (footstep/impact sounds) from sound/materials.txt: "<type letter> <texture name>"
 * per line, "//" comments; names match on their first 12 characters, case-insensitively; unknown -> concrete.
 * On PC the engine's PM_Init call loads this; here the first lookup does. */
#define HLDC_MAT_NAME	12
#define HLDC_MAT_MAX	512

static char	hldc_mat_name[HLDC_MAT_MAX][HLDC_MAT_NAME + 1];
static char	hldc_mat_type[HLDC_MAT_MAX];
static int	hldc_mat_count = -1;

static void HLDC_LoadMaterials( void )
{
	unsigned char	*file;
	char			line[512], *p;
	int				size = 0, pos = 0, n;

	hldc_mat_count = 0;
	file = COM_LoadFile( "sound/materials.txt", 5, &size );	/* 5 = heap, which COM_FreeFile frees; 0 (zone) + free() corrupted the zone */
	if ( !file )
		return;
	while ( hldc_mat_count < HLDC_MAT_MAX && PM_memfgets( file, size, &pos, line, sizeof( line ) ) )
	{
		p = line;
		while ( *p && isspace( (unsigned char)*p ) )
			p++;
		if ( !*p || ( p[0] == '/' && p[1] == '/' ) )
			continue;
		hldc_mat_type[hldc_mat_count] = (char)toupper( (unsigned char)*p++ );
		while ( *p && isspace( (unsigned char)*p ) )
			p++;
		for ( n = 0; n < HLDC_MAT_NAME && p[n] && !isspace( (unsigned char)p[n] ); n++ )
			hldc_mat_name[hldc_mat_count][n] = p[n];
		hldc_mat_name[hldc_mat_count][n] = 0;
		if ( n )
			hldc_mat_count++;
	}
	COM_FreeFile( file );
}

char PM_FindTextureType( const char *name )
{
	int i;

	if ( hldc_mat_count < 0 )
		HLDC_LoadMaterials();
	for ( i = 0; name && i < hldc_mat_count; i++ )
	{
		if ( !_strnicmp( name, hldc_mat_name[i], HLDC_MAT_NAME ) )
			return hldc_mat_type[i];
	}
	return 'C';
}

/* ---- per-player physics info string (key\value pairs the game sets for movement, e.g. long jump).
 * The DC engine has no such field in client_t, so it is kept here, one 256-byte string per player as on PC. */
#define HLDC_MAX_PLAYERS		32
#define HLDC_MAX_PHYSINFO		256

int IndexOfEdict( const void *pEdict );
char *Info_ValueForKey( char *s, char *key );
void Info_SetValueForKey( char *s, char *key, char *value, int maxsize );

static char hldc_physinfo[HLDC_MAX_PLAYERS + 1][HLDC_MAX_PHYSINFO];

static char *HLDC_PhysInfo( const void *pClient )
{
	int i = pClient ? IndexOfEdict( pClient ) : 0;

	return ( i >= 1 && i <= HLDC_MAX_PLAYERS ) ? hldc_physinfo[i] : NULL;
}

const char *HLDC_GetPhysicsKeyValue( const void *pClient, const char *key )
{
	char *s = HLDC_PhysInfo( pClient );

	return s ? Info_ValueForKey( s, (char *)key ) : "";
}

void HLDC_SetPhysicsKeyValue( const void *pClient, const char *key, const char *value )
{
	char *s = HLDC_PhysInfo( pClient );

	if ( s )
		Info_SetValueForKey( s, (char *)key, (char *)value, HLDC_MAX_PHYSINFO );
}

const char *HLDC_GetPhysicsInfoString( const void *pClient )
{
	char *s = HLDC_PhysInfo( pClient );

	return s ? s : "";
}

/* pfnCvar_DirectSet: set a registered cvar by pointer. cvar_t starts with its name in both SDK and DC layouts. */
void Cvar_Set( char *var_name, char *value );

void HLDC_Cvar_DirectSet( void *var, const char *value )
{
	if ( var && value )
		Cvar_Set( *(char **)var, (char *)value );
}

/* The disc is read-only, so creating a directory fails, as it would on any read-only medium.
 * (nodes.cpp then keeps its freshly built graph in memory instead of caching it to disk.) */
int CreateDirectoryA( const char *path, void *security )
{
	return 0;
}

/* game_shared/vcs_info.h: normally generated by the SDK's build from git */
const char *g_VCSInfo_Commit = "hlsdk-portable";
const char *g_VCSInfo_Branch = "hldc";

/* ---- variables the Dreamcast engine reads by C name (the 2001 DC game code exported them) */

short g_sModelIndexLaserDot, g_sModelIndexFireball, g_sModelIndexSmoke, g_sModelIndexWExplosion, g_sModelIndexEgonFlare;

/* The DC "friendly allies" cheat toggles this in its own game code; SDK 2.x mods have no equivalent,
 * so the cheat does not affect them. */
int gAlliesFriendly;

void HLDC_SetModelIndices( short laserdot, short fireball, short smoke, short wexplosion, short egonflare )
{
	g_sModelIndexLaserDot = laserdot;
	g_sModelIndexFireball = fireball;
	g_sModelIndexSmoke = smoke;
	g_sModelIndexWExplosion = wexplosion;
	g_sModelIndexEgonFlare = egonflare;
}
