/*
 * hldc_svapi.c -- GoldSrc SDK 2.x server enginefuncs & NEW_DLL_FUNCTIONS for HLDC_MODS builds.
 *
 * Compiled into host.c via hldc_events.c only when HLDC_MODS is set, so the Gold 2001 build
 * carries zero trace of it. Original implementation written for this engine from the public
 * Valve Half-Life 1 SDK interface (eiface.h).
 */

#include "hldc_svapi.h"

/* ---------------------------------------------------------------- NEW_DLL_FUNCTIONS */

static NEW_DLL_FUNCTIONS s_hldcNewDll;

void HLDC_RegisterNewDLLFunctions( const NEW_DLL_FUNCTIONS *pTable )
{
	if (pTable)
		memcpy(&s_hldcNewDll, pTable, sizeof(s_hldcNewDll));
	else
		memset(&s_hldcNewDll, 0, sizeof(s_hldcNewDll));
}

void HLDC_OnFreeEntPrivateData( edict_t *pEnt )
{
	if (s_hldcNewDll.pfnOnFreeEntPrivateData && pEnt && pEnt->pvPrivateData)
		s_hldcNewDll.pfnOnFreeEntPrivateData(pEnt);
}

void HLDC_GameShutdown( void )
{
	if (s_hldcNewDll.pfnGameShutdown)
		s_hldcNewDll.pfnGameShutdown();
}

int HLDC_ShouldCollide( edict_t *pentTouched, edict_t *pentOther )
{
	if (s_hldcNewDll.pfnShouldCollide && pentTouched && pentOther)
		return s_hldcNewDll.pfnShouldCollide(pentTouched, pentOther);
	return 1;
}

/* ---------------------------------------------------------------- groupinfo mask */

static int s_hldcGroupMask;
static int s_hldcGroupOp;

void PF_SetGroupMask( int mask, int op )
{
	s_hldcGroupMask = mask;
	s_hldcGroupOp = op;
}

void HLDC_ResetGroupMask( void )
{
	s_hldcGroupMask = 0;
	s_hldcGroupOp = GROUP_OP_AND;
}

int HLDC_CheckGroupMask( const edict_t *ent )
{
	if (!s_hldcGroupMask || !ent || !ent->v.groupinfo)
		return 1;

	if (s_hldcGroupOp == GROUP_OP_AND)
		return (ent->v.groupinfo & s_hldcGroupMask) != 0;

	return (ent->v.groupinfo & s_hldcGroupMask) == 0;
}

/* ---------------------------------------------------------------- single-player enginefuncs_t */

void PF_AddServerCommand( char *cmd_name, void (*function)(void) )
{
	if (!cmd_name || !cmd_name[0] || !function)
		return;
	Cmd_AddCommand(cmd_name, (xcommand_t)function);
}

int PF_CheckParm( char *parm, char **ppnext )
{
	int i;

	if (ppnext)
		*ppnext = NULL;
	if (!parm)
		return 0;

	i = COM_CheckParm(parm);
	if (i && ppnext && (i + 1) < com_argc)
		*ppnext = com_argv[i + 1];
	return i;
}

int PF_GetFileSize( char *filename )
{
	if (!filename || !filename[0])
		return -1;
	return COM_FileSize(filename);
}

void PF_Cvar_DirectSet( cvar_t *var, char *value )
{
	if (!var || !var->name || !value)
		return;
	Cvar_Set(var->name, value);
}

const char *PF_GetPlayerAuthId( edict_t *e )
{
	if (!e || e->free)
		return "";
	return "VALVE_ID_LOOPBACK";
}

/* ---------------------------------------------------------------- FatPVS / FatPAS / CheckVisibility */

extern byte *SV_FatPVS( float *org );

static int	s_hldcFatPasBytes;
static byte	s_hldcFatPas[MAX_MAP_LEAFS / 8];

static void HLDC_AddToFatPAS( vec_t *org, mnode_t *node )
{
	int			i;
	byte		*pas;
	mclipplane_t *plane;
	float		d;

	while (1)
	{
		if (node->contents < 0)
		{
			if (node->contents != CONTENTS_SOLID)
			{
				int leafnum = (int)((mleaf_t *)node - sv.worldmodel->leafs);
				pas = CM_LeafPAS(leafnum);
				for (i = 0; i < s_hldcFatPasBytes; i++)
					s_hldcFatPas[i] |= pas[i];
			}
			return;
		}

		plane = node->plane;
		d = DotProduct(org, g_planeNormalTable[plane->normalindex].normal) - plane->dist;
		if (d > 8.0f)
			node = node->children[0];
		else if (d < -8.0f)
			node = node->children[1];
		else
		{
			HLDC_AddToFatPAS(org, node->children[0]);
			node = node->children[1];
		}
	}
}

unsigned char *PF_SetFatPVS( float *org )
{
	if (!org || !sv.worldmodel || !sv.worldmodel->nodes)
		return NULL;
	return SV_FatPVS(org);
}

unsigned char *PF_SetFatPAS( float *org )
{
	if (!org || !sv.worldmodel || !sv.worldmodel->nodes)
		return NULL;

	s_hldcFatPasBytes = (sv.worldmodel->numleafs + 31) >> 3;
	if (s_hldcFatPasBytes > (int)sizeof(s_hldcFatPas))
		s_hldcFatPasBytes = (int)sizeof(s_hldcFatPas);
	memset(s_hldcFatPas, 0, s_hldcFatPasBytes);
	HLDC_AddToFatPAS(org, sv.worldmodel->nodes);
	return s_hldcFatPas;
}

int PF_CheckVisibility( const edict_t *entity, unsigned char *pset )
{
	int i;

	if (!entity)
		return 0;
	if (!pset)
		return 1;
	if (!sv.worldmodel)
		return 0;

	if (entity->num_leafs < 0)
		return CM_HeadnodeVisible(&sv.worldmodel->nodes[entity->leafnums[0]], pset) ? 1 : 0;

	if (!entity->leafnums)
		return 0;

	for (i = 0; i < entity->num_leafs; i++)
	{
		int leaf = entity->leafnums[i];
		if (leaf >= 0 && (pset[leaf >> 3] & (1 << (leaf & 7))))
			return 1;
	}

	return 0;
}
