/*
 * hldc_clapi.c -- the client engine function table (cl_enginefunc_t) for HLDC_MODS builds.
 *
 * The 2001 Dreamcast client calls engine functions directly, so the engine never filled this table.
 * SDK 2.x mod client code calls gEngfuncs.pfnX(...) instead, so mod builds fill every member the DC
 * table has plus the SDK 2.x functions HUD and event code use most, each on the engine's own code.
 * Written for this engine from the public SDK interface (cdll_int.h). Included into eng_cdll_int.c
 * only when HLDC_MODS is set.
 */

/* client.h and keys.h are already included by eng_cdll_int.c (neither has an include guard) */
#include "pmove.h"
#include "text_draw.h"

extern float	RandomFloat( float flLow, float flHigh );
extern int		RandomLong( long lLow, long lHigh );
extern int		Draw_String( int x, int y, char *str );
extern int		Draw_StringLen( char *psz );
extern struct model_s *SPR_GetModel( HSPRITE_t hSprite );
extern void		Draw_FillRGBA( int x, int y, int w, int h, int r, int g, int b, int a );
extern int		TextMessageDrawCharacter( int x, int y, int number, int r, int g, int b );

/* ---------------------------------------------------------------- members the DC table already had */

static cvar_t *CLAPI_RegisterVariable( char *name, char *value, int flags )
{
	cvar_t *var;

	if (!name || !*name || !value || Cmd_Exists(name))
		return NULL;
	var = Cvar_FindVar(name);
	if (var)
		return var;

	/* Keep the name with the record so callers may reuse their input buffer. */
	var = Z_Malloc(sizeof(*var) + strlen(name) + 1);
	var->name = (char *)(var + 1);
	strcpy(var->name, name);
	var->string = value;
	var->flags = flags | FCVAR_CLIENTDLL;
	Cvar_RegisterVariable(var);
	return var;
}

static cvar_t *CLAPI_GetFirstCvarPtr( void )
{
	return cvar_vars;
}

static float CLAPI_GetCvarFloat( char *szName )
{
	return Cvar_VariableValue(szName);
}

static char *CLAPI_GetCvarString( char *szName )
{
	return Cvar_VariableString(szName);
}

/* PC plays these at the listener with no attenuation ("UI" sounds). */
static void CLAPI_PlaySfx( sfx_t *sfx, float volume, const float *origin, int pitch )
{
	vec3_t org;

	if (!sfx)
		return;
	if (origin)
	{
		VectorCopy(origin, org);
	}
	else
	{
		VectorCopy(cl.simorg, org);
	}
	S_StartDynamicSound(cl.playernum + 1, origin ? CHAN_AUTO : CHAN_ITEM, sfx, org, volume,
		origin ? ATTN_NORM : ATTN_NONE, 0, pitch);
}

static void CLAPI_PlaySoundByName( char *szSound, float volume )
{
	if (szSound && szSound[0])
		CLAPI_PlaySfx(S_FindName(szSound), volume, NULL, PITCH_NORM);
}

static void CLAPI_PlaySoundByIndex( int iSound, float volume )
{
	if (iSound > 0 && iSound < MAX_SOUNDS)
		CLAPI_PlaySfx(cl.sound_precache[iSound], volume, NULL, PITCH_NORM);
}

static int CLAPI_DrawConsoleString( int x, int y, char *string )
{
	return Draw_String(x, y, string);
}

static void CLAPI_DrawConsoleStringLen( const char *string, int *length, int *height )
{
	if (length)
		*length = Draw_StringLen((char *)string);
	if (height)
		*height = Font_CharHeight((dcfont_t *)draw_chars);
}

/* ---------------------------------------------------------------- SDK 2.x additions */

static struct cl_entity_s *CLAPI_GetLocalPlayer( void )
{
	return &cl_entities[cl.playernum + 1];
}

static struct cl_entity_s *CLAPI_GetViewModel( void )
{
	return &cl.viewent;
}

static struct cl_entity_s *CLAPI_GetEntityByIndex( int idx )
{
	if (idx < 0 || idx >= cl.num_entities)
		return NULL;
	return &cl_entities[idx];
}

static float CLAPI_GetClientTime( void )
{
	return cl.time;
}

static float CLAPI_GetClientOldTime( void )
{
	return cl.oldtime;
}

static void CLAPI_GetViewAngles( float *angles )
{
	VectorCopy(cl.viewangles, angles);
}

static void CLAPI_SetViewAngles( const float *angles )
{
	VectorCopy(angles, cl.viewangles);
}

static int CLAPI_GetMaxClients( void )
{
	return cl.maxclients;
}

/* PC returns the map path ("maps/c1a0.bsp"). */
static const char *CLAPI_GetLevelName( void )
{
	return cl.worldmodel ? cl.worldmodel->name : "";
}

static const char *CLAPI_GetGameDirectory( void )
{
	static char dir[MAX_QPATH];

	COM_FileBase(com_gamedir, dir);
	return dir;
}

static struct cvar_s *CLAPI_GetCvarPointer( const char *szName )
{
	return Cvar_FindVar((char *)szName);
}

/* Like COM_Parse, but the token goes to the caller's buffer (SDK contract: at least 1024 bytes). */
static char *CLAPI_ParseFile( const char *data, const char *token )
{
	char *next = COM_Parse((char *)data);

	strcpy((char *)token, com_token);
	return next;
}

static const char *CLAPI_ServerInfoValue( const char *key )
{
	return Info_ValueForKey(cl.serverinfo, (char *)key);
}

static const char *CLAPI_PlayerInfoValue( int playerNum, const char *key )
{
	if (playerNum < 0 || playerNum >= MAX_CLIENTS)
		return "";
	return Info_ValueForKey(cl.players[playerNum].userinfo, (char *)key);
}

/* PC draws these in numbered notify lines at the top of the screen; the DC console has no such area,
 * so they go to the console (and the HLDC_PROFILE overlay). */
static void CLAPI_Con_NPrintf( int pos, const char *fmt, ... )
{
	va_list	argptr;
	char	text[512];

	va_start(argptr, fmt);
	vsprintf(text, fmt, argptr);
	va_end(argptr);
	Con_Printf("%s\n", text);
}

static int CLAPI_CheckParm( const char *parm, const char **ppnext )
{
	int i = COM_CheckParm((char *)parm);

	if (ppnext)
		*ppnext = (i && i + 1 < com_argc) ? com_argv[i + 1] : NULL;
	return i;
}

static float CLAPI_GetClientMaxspeed( void )
{
	return cl.maxspeed;
}

static int CLAPI_IsNoClipping( void )
{
	return cl.frames[cls.netchan.outgoing_sequence & cl_update_mask].playerstate[cl.playernum].movetype == MOVETYPE_NOCLIP;
}

/* Same as svc_weaponanim. */
static void CLAPI_WeaponAnim( int iAnim, int body )
{
	cl.weaponstarttime = 0.0f;
	cl.weaponsequence = iAnim;
	cl.viewent.baseline.body = body;
}

/* Precached models return their index; anything else is loaded and gets index -1, as on PC. */
static struct model_s *CLAPI_LoadModel( const char *modelname, int *index )
{
	int i;

	for (i = 1; i < MAX_MODELS && cl.model_precache[i]; i++)
	{
		if (!Q_strcasecmp(cl.model_precache[i]->name, (char *)modelname))
		{
			if (index)
				*index = i;
			return cl.model_precache[i];
		}
	}
	if (index)
		*index = -1;
	return Mod_ForName((char *)modelname, FALSE);
}

static struct model_s *CLAPI_GetModelByIndex( int index )
{
	if (index < 0 || index >= MAX_MODELS)
		return NULL;
	return cl.model_precache[index];
}

static float CLAPI_GetGravity( void )
{
	return movevars.gravity;
}

/* The key name bound to a command, e.g. "+attack" -> "MOUSE1". */
static const char *CLAPI_Key_LookupBinding( const char *pBinding )
{
	int i;

	for (i = 0; i < 256; i++)
	{
		if (keybindings[i] && !Q_strcasecmp(keybindings[i], (char *)pBinding))
			return Key_KeynumToString(i);
	}
	return NULL;
}

static int CLAPI_Con_IsVisible( void )
{
	return key_dest == key_console;
}

static void CLAPI_GetScreenFade( struct screenfade_s *fade )
{
	if (fade)
		*fade = cl.sf;
}

static void CLAPI_SetScreenFade( struct screenfade_s *fade )
{
	if (fade)
		cl.sf = *fade;
}

static void CLAPI_PlaySoundAtLocation( const char *szSound, float volume, const float *origin )
{
	if (szSound && szSound[0])
		CLAPI_PlaySfx(S_FindName((char *)szSound), volume, origin, PITCH_NORM);
}

static void CLAPI_PlaySoundAtPitch( const char *szSound, float volume, int pitch )
{
	if (szSound && szSound[0])
		CLAPI_PlaySfx(S_FindName((char *)szSound), volume, NULL, pitch);
}

static byte *CLAPI_LoadFile( const char *path, int usehunk, int *pLength )
{
	return COM_LoadFile((char *)path, usehunk, pLength);
}

static int CLAPI_RandomLong( int lLow, int lHigh )
{
	return RandomLong(lLow, lHigh);
}

static struct pmtrace_s *CLAPI_PM_TraceLine( float *start, float *end, int flags, int usehull, int ignore_pe )
{
	static pmtrace_t result;
	static physent_t visible[MAX_VISEDICTS + 1];
	physent_t *ents;
	cl_entity_t *entity;
	model_t *model;
	int count, i, ignore, oldhull;

	memset(&result, 0, sizeof(result));
	result.fraction = 1.0f;
	result.ent = -1;
	if (end)
		VectorCopy(end, result.endpos);
	if (!start || !end || !cl.worldmodel || usehull < 0 || usehull > 2 ||
		(flags != PM_TRACELINE_ANYVISIBLE && flags != PM_TRACELINE_PHYSENTSONLY))
		return &result;

	if (flags == PM_TRACELINE_ANYVISIBLE)
	{
		if (cl_numvisedicts < 0 || cl_numvisedicts > MAX_VISEDICTS ||
			(cl_numvisedicts > 0 && !cl_visedicts))
			return &result;
		memset(&visible[0], 0, sizeof(visible[0]));
		visible[0].model = cl.worldmodel;
		visible[0].solid = SOLID_BSP;
		count = 1;
		for (i = 0; i < cl_numvisedicts && count < MAX_VISEDICTS + 1; i++)
		{
			entity = &cl_visedicts[i];
			model = entity->model;
			if (entity->index <= 0 || !model)
				continue;

			ents = &visible[count++];
			memset(ents, 0, sizeof(*ents));
			VectorCopy(model->mins, ents->mins);
			VectorCopy(model->maxs, ents->maxs);
			if (model->type == mod_brush)
			{
				ents->model = model;
				ents->solid = SOLID_BSP;
			}
			else if (model->type == mod_studio)
			{
				ents->studiomodel = model;
				ents->solid = SOLID_BBOX;
			}
			else
			{
				ents->solid = SOLID_BBOX;
			}
			ents->info = entity->index;
			VectorCopy(entity->origin, ents->origin);
			VectorCopy(entity->angles, ents->angles);
			ents->skin = entity->skin;
			ents->rendermode = entity->rendermode;
			ents->frame = entity->frame;
			ents->sequence = entity->sequence;
			memcpy(ents->controller, entity->controller, sizeof(ents->controller));
			memcpy(ents->blending, entity->blending, sizeof(ents->blending));
		}
		ents = visible;
	}
	else
	{
		if (pmove.numphysent < 1 || pmove.numphysent > MAX_PHYSENTS)
			return &result;
		ents = pmove.physents;
		count = pmove.numphysent;
	}

	ignore = (ignore_pe >= 0 && ignore_pe < count) ? ignore_pe : -1;
	oldhull = pmove.usehull;
	pmove.usehull = usehull;
	result = PM_PlayerMoveMod(start, end, ents, count, ignore);
	pmove.usehull = oldhull;
	return &result;
}

/* ---------------------------------------------------------------- the table */

void CL_FillEngineFuncs( cl_enginefunc_t *t )
{
	memset(t, 0, sizeof(*t));

	t->pfnSPR_Load = SPR_Load;
	t->pfnSPR_Frames = SPR_Frames;
	t->pfnSPR_Height = SPR_Height;
	t->pfnSPR_Width = SPR_Width;
	t->pfnSPR_Set = SPR_Set;
	t->pfnSPR_Draw = SPR_Draw;
	t->pfnSPR_DrawHoles = SPR_DrawHoles;
	t->pfnSPR_DrawAdditive = SPR_DrawAdditive;
	t->pfnSPR_EnableScissor = SPR_EnableScissor;
	t->pfnSPR_DisableScissor = SPR_DisableScissor;
	t->pfnSPR_GetList = SPR_GetList;
	t->pfnFillRGBA = Draw_FillRGBA;
	t->pfnGetScreenInfo = GetScreenInfo;
	t->pfnSetCrosshair = SetCrosshair;
	t->pfnRegisterVariable = CLAPI_RegisterVariable;
	t->pfnGetCvarFloat = CLAPI_GetCvarFloat;
	t->pfnGetCvarString = CLAPI_GetCvarString;
	t->pfnAddCommand = Cmd_AddClientCommand;
	t->pfnHookUserMsg = (void *)CL_HookUserMsg;
	t->pfnServerCmd = ServerCmd;
	t->pfnClientCmd = ClientCmd;
	t->pfnGetPlayerInfo = HUD_GetPlayerInfo;
	t->pfnPlaySoundByName = CLAPI_PlaySoundByName;
	t->pfnPlaySoundByIndex = CLAPI_PlaySoundByIndex;
	t->pfnAngleVectors = AngleVectors;
	t->pfnTextMessageGet = TextMessageGet;
	t->pfnDrawCharacter = TextMessageDrawCharacter;
	t->pfnDrawConsoleString = CLAPI_DrawConsoleString;
	t->pfnDrawConsoleStringLen = CLAPI_DrawConsoleStringLen;
	t->pfnConsolePrint = ConsolePrint;
	t->pfnCenterPrint = CenterPrint;

	t->pfnHookEvent = CL_HookEvent;
	t->pfnPrecacheEvent = CL_PrecacheEventLocal;
	t->pfnPlaybackEvent = CL_PlaybackEventLocal;
	t->pEventAPI = &hldc_event_api;

	t->GetLocalPlayer = CLAPI_GetLocalPlayer;
	t->GetViewModel = CLAPI_GetViewModel;
	t->GetEntityByIndex = CLAPI_GetEntityByIndex;
	t->GetClientTime = CLAPI_GetClientTime;
	t->pfnGetClientOldTime = CLAPI_GetClientOldTime;
	t->GetViewAngles = CLAPI_GetViewAngles;
	t->SetViewAngles = CLAPI_SetViewAngles;
	t->GetMaxClients = CLAPI_GetMaxClients;
	t->pfnGetLevelName = CLAPI_GetLevelName;
	t->pfnGetGameDirectory = CLAPI_GetGameDirectory;
	t->pfnGetCvarPointer = CLAPI_GetCvarPointer;
	t->COM_ParseFile = CLAPI_ParseFile;
	t->ServerInfo_ValueForKey = CLAPI_ServerInfoValue;
	t->PlayerInfo_ValueForKey = CLAPI_PlayerInfoValue;
	t->Con_NPrintf = CLAPI_Con_NPrintf;
	t->CheckParm = CLAPI_CheckParm;
	t->GetClientMaxspeed = CLAPI_GetClientMaxspeed;
	t->IsNoClipping = CLAPI_IsNoClipping;
	t->pfnWeaponAnim = CLAPI_WeaponAnim;
	t->CL_LoadModel = CLAPI_LoadModel;
	t->pfnGetModelByIndex = CLAPI_GetModelByIndex;
	t->pfnGetGravity = CLAPI_GetGravity;
	t->Key_LookupBinding = CLAPI_Key_LookupBinding;
	t->Con_IsVisible = CLAPI_Con_IsVisible;
	t->pfnGetScreenFade = CLAPI_GetScreenFade;
	t->pfnSetScreenFade = CLAPI_SetScreenFade;
	t->pfnPlaySoundByNameAtLocation = CLAPI_PlaySoundAtLocation;
	t->pfnPlaySoundByNameAtPitch = CLAPI_PlaySoundAtPitch;
	t->COM_LoadFile = CLAPI_LoadFile;
	t->COM_FreeFile = COM_FreeFile;
	t->pfnRandomFloat = RandomFloat;
	t->pfnRandomLong = CLAPI_RandomLong;
	t->Cmd_Argc = Cmd_Argc;
	t->Cmd_Argv = Cmd_Argv;
	t->Cvar_Set = Cvar_Set;
	t->Cvar_SetValue = Cvar_SetValue;
	t->GetFirstCvarPtr = CLAPI_GetFirstCvarPtr;
	t->GetSpritePointer = SPR_GetModel;
	t->PM_TraceLine = CLAPI_PM_TraceLine;
}
