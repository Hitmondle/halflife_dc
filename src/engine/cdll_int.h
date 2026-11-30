//
//  cdll_int.h
//
// 4-23-98  
// JOHN:  client dll interface declarations
//

#ifndef CDLL_INT_H
#define CDLL_INT_H

// this file is included by both the engine and the client-dll,
// so make sure engine declarations aren't done twice

typedef int HSPRITE;	// handle to a graphic
typedef int HSPRITE_t;	// engine alias (avoids the Win32 HSPRITE handle name)

#define SCRINFO_SCREENFLASH 1
#define SCRINFO_STRETCHED	2

typedef struct
{
	int		iSize;
	int		iWidth;
	int		iHeight;
	int		iFlags;
	int		iCharHeight;
	short	charWidths[256];
} SCREENINFO;


typedef struct client_data_s
{
	// fields that cannot be modified  (ie. have no effect if changed)
	vec3_t origin;

	// fields that can be changed by the cldll
	float viewheight;
	float maxspeed;
	vec3_t viewangles;
	vec3_t punchangle;
	int		iKeyBits; // Keyboard bits
	int		iWeaponBits;
	float	fov;	// field of view
	float	view_idlescale; // view shake/rotate
	float   mouse_sensitivity;
} client_data_t;

typedef struct client_sprite_s
{
	char szName[64];
	char szSprite[64];
	int hspr;
	int iRes;
	wrect_t rc;
} client_sprite_t;

typedef struct
{
	int		effect;
	byte	r1, g1, b1, a1;		// 2 colors for effects
	byte	r2, g2, b2, a2;
	float	x;
	float	y;
	float	fadein;
	float	fadeout;
	float	holdtime;
	float	fxtime;
	const char* pName;
	const char* pMessage;
} client_textmessage_t;

typedef struct
{
	char* name;
	short ping;
	byte thisplayer;  // TRUE if this is the calling player

// stuff that's unused at the moment,  but should be done
	byte spectator;
	byte packetloss;
} hud_player_info_t;


// this is by no means complete,  or even accurate
typedef struct cl_enginefuncs_s
{
	// sprite handlers
	HSPRITE_t (*pfnSPR_Load)			(const char* szPicName);
	int		(*pfnSPR_Frames)		(HSPRITE_t hPic);
	int		(*pfnSPR_Height)		(HSPRITE_t hPic, int frame);
	int		(*pfnSPR_Width)			(HSPRITE_t hPic, int frame);
	void	(*pfnSPR_Set)			(HSPRITE_t hPic, int r, int g, int b);
	void	(*pfnSPR_Draw)			(int frame, int x, int y, const wrect_t* prc);
	void	(*pfnSPR_DrawHoles)		(int frame, int x, int y, const wrect_t* prc);
	void	(*pfnSPR_DrawAdditive)	(int frame, int x, int y, const wrect_t* prc);
	void	(*pfnSPR_EnableScissor)	(int x, int y, int width, int height);
	void	(*pfnSPR_DisableScissor)(void);
	client_sprite_t* (*pfnSPR_GetList)		(char* psz, int* piCount);

	// screen handlers
	void	(*pfnFillRGBA)			(int x, int y, int width, int height, int r, int g, int b, int a);
	int		(*pfnGetScreenInfo)		(SCREENINFO* pscrinfo);
	void	(*pfnSetCrosshair)		(HSPRITE_t hspr, wrect_t rc, int r, int g, int b);

	// cvar handlers
#if HLDC_MODS
	struct cvar_s *(*pfnRegisterVariable)(char *name, char *value, int flags);
#else
	int		(*pfnRegisterVariable)  (char* szName, char* szValue, int flags);
#endif
	float	(*pfnGetCvarFloat)		(char* szName);
	char* (*pfnGetCvarString)		(char* szName);

	// command handlers
	int		(*pfnAddCommand)		(char* cmd_name, void (*function)(void));
	int		(*pfnHookUserMsg)		(char* szMsgName, pfnUserMsgHook pfn);
	int		(*pfnServerCmd)			(char* szCmdString);
	int		(*pfnClientCmd)			(char* szCmdString);

	void	(*pfnGetPlayerInfo)		(int ent_num, hud_player_info_t* pinfo);

	// sound handlers
	void	(*pfnPlaySoundByName)	(char* szSound, float volume);
	void	(*pfnPlaySoundByIndex)	(int iSound, float volume);

	// vector helpers
	void  (*pfnAngleVectors)		(const float* vecAngles, float* forward, float* right, float* up);

	// text message system
	client_textmessage_t	*(*pfnTextMessageGet)	( const char *pName );
	int	  (*pfnDrawCharacter)		( int x, int y, int number, int r, int g, int b );
	int   (*pfnDrawConsoleString)	( int x, int y, char *string );
	void  (*pfnDrawConsoleStringLen) (  const char *string, int *length, int *height );
	void  (*pfnConsolePrint) ( const char *string );
	void  (*pfnCenterPrint) ( const char *string );

#if HLDC_MODS
	// SDK 2.x members the DC engine implements for mod client code. Appended, so the DC layout above is
	// unchanged; filled by ClientDLL_Init and handed to the client's Initialize().
	void  (*pfnHookEvent) ( char *name, void (*pfnEvent)( struct event_args_s *args ) );
	unsigned short (*pfnPrecacheEvent) ( int type, const char *psz );
	void  (*pfnPlaybackEvent) ( int flags, const struct edict_s *pInvoker, unsigned short eventindex, float delay,
		float *origin, float *angles, float fparam1, float fparam2, int iparam1, int iparam2, int bparam1, int bparam2 );
	struct event_api_s *pEventAPI;

	// SDK 2.x client engine functions HUD and event code use most (src/engine/hldc_clapi.c).
	struct cl_entity_s *(*GetLocalPlayer)( void );
	struct cl_entity_s *(*GetViewModel)( void );
	struct cl_entity_s *(*GetEntityByIndex)( int idx );
	float	(*GetClientTime)( void );
	float	(*pfnGetClientOldTime)( void );
	void	(*GetViewAngles)( float *angles );
	void	(*SetViewAngles)( const float *angles );
	int		(*GetMaxClients)( void );
	const char *(*pfnGetLevelName)( void );
	const char *(*pfnGetGameDirectory)( void );
	struct cvar_s *(*pfnGetCvarPointer)( const char *szName );
	char*	(*COM_ParseFile)( const char *data, const char *token );
	const char *(*ServerInfo_ValueForKey)( const char *key );
	const char *(*PlayerInfo_ValueForKey)( int playerNum, const char *key );
	void	(*Con_NPrintf)( int pos, const char *fmt, ... );
	int		(*CheckParm)( const char *parm, const char **ppnext );
	float	(*GetClientMaxspeed)( void );
	int		(*IsNoClipping)( void );
	void	(*pfnWeaponAnim)( int iAnim, int body );
	struct model_s *(*CL_LoadModel)( const char *modelname, int *index );
	struct model_s *(*pfnGetModelByIndex)( int index );
	float	(*pfnGetGravity)( void );
	const char *(*Key_LookupBinding)( const char *pBinding );
	int		(*Con_IsVisible)( void );
	void	(*pfnGetScreenFade)( struct screenfade_s *fade );
	void	(*pfnSetScreenFade)( struct screenfade_s *fade );
	void	(*pfnPlaySoundByNameAtLocation)( const char *szSound, float volume, const float *origin );
	void	(*pfnPlaySoundByNameAtPitch)( const char *szSound, float volume, int pitch );
	byte*	(*COM_LoadFile)( const char *path, int usehunk, int *pLength );
	void	(*COM_FreeFile)( void *buffer );
	float	(*pfnRandomFloat)( float flLow, float flHigh );
	int		(*pfnRandomLong)( int lLow, int lHigh );
	int (*Cmd_Argc)( void );
	char *(*Cmd_Argv)( int arg );
	void (*Cvar_Set)( char *name, char *value );
	void (*Cvar_SetValue)( char *name, float value );
	struct cvar_s *(*GetFirstCvarPtr)( void );
	struct model_s *(*GetSpritePointer)( HSPRITE_t hSprite );
	struct pmtrace_s *(*PM_TraceLine)( float *start, float *end, int flags, int usehull, int ignore_pe );
#endif
} cl_enginefunc_t;


// ! duplicate macro's!  really bad coding practice
// buttons
#define IN_ATTACK		(1<<0)
#define IN_JUMP			(1<<1)
#define IN_DUCK			(1<<2)
#define IN_FORWARD		(1<<3)
#define IN_BACK			(1<<4)
#define IN_USE			(1<<5)
#define IN_CANCEL			(1<<6)
#define IN_LEFT			(1<<7)
#define IN_RIGHT			(1<<8)
#define IN_MOVELEFT		(1<<9)
#define IN_MOVERIGHT	(1<<10)
#define IN_ATTACK2		(1<<11)
#define IN_RUN			(1<<12)
#define IN_RELOAD			(1<<13)
#define IN_ALT1			(1<<14)
#define IN_ALT2			(1<<15)


#define CLDLL_INTERFACE_VERSION		6

extern void ClientDLL_Init( void ); // from eng_cdll_int.c
extern void ClientDLL_Shutdown( void );
extern void ClientDLL_HudInit( void );
void __declspec( dllexport ) ClientDLL_HudVidInit( void );
extern void	ClientDLL_UpdateClientData( void );
extern void ClientDLL_HudRedraw( int intermission );
extern void ClientDLL_DemoUpdateClientData( client_data_t* cdat );
extern void ClientDLL_HudReset( void );

#endif // CDLL_INT_H
