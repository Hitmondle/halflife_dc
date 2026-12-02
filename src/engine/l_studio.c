// l_studio.c - studio model loading

#include "quakedef.h"
#include "studio.h"

int giTextureSize;

extern char loadname[32];
extern void CL_PollProgressBar( void );
extern void DC_TouchTexture( int texnum );

//=============================================================================

/*
=================
Mod_LoadStudioModel
=================
*/
void Mod_LoadStudioModel( model_t* mod, void* buffer )
{
	int					i;
	byte* pin;
	studiohdr_t* phdr;
	mstudiotexture_t* ptexture;
	int					total;
	int					version;
	byte* pData;
	byte* pPal;

	pin = (byte*)buffer;
	phdr = (studiohdr_t*)pin;

	version = LittleLong(phdr->version);
	if (version != STUDIO_VERSION)
	{
		memset(phdr, 0, sizeof(*phdr));
		strcpy(phdr->name, "bogus");
		phdr->length = sizeof(*phdr);
		phdr->texturedataindex = sizeof(*phdr);
	}
	phdr->version = 0xC0EDBEEF;

	if (phdr->numbones > MAXSTUDIOBONES)
		Sys_Error("Too damn many bones in %s!\n", mod->name);

	mod->type = mod_studio;
	mod->flags = phdr->flags;

	// the raw texture data doesn't need to stay resident once it has been
	// uploaded, so only the header and texture directory get cached
	total = phdr->length;
	if (phdr->textureindex != 0)
		total -= (phdr->length - phdr->texturedataindex);

	STUDIO_CACHE_ALLOC(mod, total);
	if (!mod->cache.data)
		return;

	if (phdr->textureindex != 0 && phdr->numtextures > 0)
	{
		ptexture = (mstudiotexture_t*)(pin + phdr->textureindex);

		for (i = 0; i < phdr->numtextures; i++, ptexture++)
		{
			char name[260];
			int texofs;
			int texBytes;

			CL_PollProgressBar();

			strcpy(name, mod->name);
			strcat(name, ptexture->name);

			if (ptexture->index & 3)
		Sys_Error("Model %s has misaligned textures - run it through a newer studiomdl.exe!", mod->name);

			texofs = ptexture->index;
			pData = STUDIO_TEXDATA(pin, texofs, ptexture);
			if (*(int*)pData == 0x58494247) /* "GBIX" - PVR textures */
			{
				// PVR textures carry their own dimensions in the texture data
				ptexture->index = GL_LoadTexture(name, GLT_STUDIO, *(short*)(pData + 0x1C), *(short*)(pData + 0x1E),
					pData, FALSE, TEX_TYPE_GBIX, NULL);
			}
			else
			{
				texBytes = ptexture->width * ptexture->height;

				pPal = STUDIO_TEXPAL(pin, texofs, pData, texBytes);
				ptexture->index = GL_LoadTexture(name, GLT_STUDIO, ptexture->width, ptexture->height,
					pData, FALSE, TEX_TYPE_NONE, pPal);
			}

			DC_TouchTexture(ptexture->index);
		}
	}

	STUDIO_FINISH(mod, pin, total);
}

int Mod_IsStudioNeoModel( const studiohdr_t* phdr )
{
	if (phdr->version == 0xC0EDBABE)
		return TRUE;
	if (phdr->version == 0xC0EDBEEF)
		return FALSE;
	return FALSE;
}


void Mod_FreeStudioTextures( void* buffer )
{
	studiohdr_t* phdr = (studiohdr_t*)buffer;
	mstudiotexture_t* texture;
	int			i;

	if (phdr->version == 0xC0EDBEEF || phdr->version == 0xC0EDBABE)
	{
		if (phdr->textureindex != 0)
		{
			texture = (mstudiotexture_t*)((byte*)phdr + phdr->textureindex);
			for (i = 0; i < phdr->numtextures; i++, texture++)
				DC_ReleaseTexture(texture->index);
		}
	}
}

void Mod_TouchStudioTextures( void* buffer )
{
	studiohdr_t* phdr = (studiohdr_t*)buffer;
	mstudiotexture_t* texture;
	int			i;

	if (phdr->version == 0xC0EDBEEF || phdr->version == 0xC0EDBABE)
	{
		if (Mod_IsStudioNeoModel(phdr))
			Mod_TouchStudioNeoTextures(buffer);
		else if (phdr->textureindex != 0)
		{
			texture = (mstudiotexture_t*)((byte*)phdr + phdr->textureindex);
			for (i = 0; i < phdr->numtextures; i++, texture++)
				DC_TouchTexture(texture->index);
		}
	}
}

/*
=================
Mod_LoadStudioNeoModel

The Dreamcast's Neo studio path uses the same on-disk studio header and PVR
upload rules as the normal studio loader.  It remains a separate entry point
because model dispatch selects it by the Neo model marker.
=================
*/
void Mod_LoadStudioNeoModel( model_t* mod, void* buffer )
{
	int					i;
	byte*				pin;
	studiohdr_t*		phdr;
	mstudiotexture_t*	ptexture;
	int					total;
	int					version;
	byte*				pData;
	byte*				pPal;

	pin = (byte*)buffer;
	phdr = (studiohdr_t*)pin;

	version = LittleLong(phdr->version);
	if (version != STUDIO_VERSION)
	{
		memset(phdr, 0, sizeof(*phdr));
		strcpy(phdr->name, "bogus");
		phdr->length = sizeof(*phdr);
		phdr->texturedataindex = sizeof(*phdr);
	}
	phdr->version = 0xC0EDBABE;

	if (phdr->numbones > MAXSTUDIOBONES)
		Sys_Error("Too damn many bones in %s!\n", mod->name);

	mod->type = mod_studio;
	mod->flags = phdr->flags;

	total = phdr->length;
	if (phdr->textureindex != 0)
		total -= phdr->length - phdr->texturedataindex;

	STUDIO_CACHE_ALLOC(mod, total);
	if (!mod->cache.data)
		return;

	if (phdr->textureindex != 0 && phdr->numtextures > 0)
	{
		ptexture = (mstudiotexture_t*)(pin + phdr->textureindex);

		for (i = 0; i < phdr->numtextures; i++, ptexture++)
		{
			char name[260];
			int texofs;
			int texBytes;

			CL_PollProgressBar();
			strcpy(name, mod->name);
			strcat(name, ptexture->name);

			if (ptexture->index & 3)
		Sys_Error("Model %s has misaligned textures - run it through a newer studiomdl.exe!", mod->name);

			texofs = ptexture->index;
			pData = STUDIO_TEXDATA(pin, texofs, ptexture);
			if (*(int*)pData == 0x58494247)
			{
				ptexture->index = GL_LoadTexture(name, GLT_STUDIO, *(short*)(pData + 0x1C), *(short*)(pData + 0x1E),
					pData, FALSE, TEX_TYPE_GBIX, NULL);
			}
			else
			{
				texBytes = ptexture->width * ptexture->height;
				pPal = STUDIO_TEXPAL(pin, texofs, pData, texBytes);
				ptexture->index = GL_LoadTexture(name, GLT_STUDIO, ptexture->width, ptexture->height,
					pData, FALSE, TEX_TYPE_NONE, pPal);
			}

			DC_TouchTexture(ptexture->index);
		}
	}

	STUDIO_FINISH(mod, pin, total);
}

/*
=================
Mod_TouchStudioNeoTextures
=================
*/
void Mod_TouchStudioNeoTextures( void* buffer )
{
	studiohdr_t* phdr = (studiohdr_t*)buffer;
	mstudiotexture_t* texture;
	int i;

	if (phdr->version == 0xC0EDBABE)
	{
		if (phdr->textureindex != 0)
		{
			texture = (mstudiotexture_t*)((byte*)phdr + phdr->textureindex);
			for (i = 0; i < phdr->numtextures; i++, texture++)
				DC_TouchTexture(texture->index);
		}
	}
}

#if HLDC_MODS
/*
 * Mod builds stream studio-model textures. PC models carry up to ~400 KB of texture data, which the
 * whole-file load needed in one contiguous temp block together with the rest of the file (OpFor of1a1:
 * "not enough space for models/hgrunt_opfor.mdl"). Only bytes 0..texturedataindex-1 are loaded directly into
 * a locked mod->cache block (avoiding both the duplicate temp copy and g_mnemo.last_temp / LRU eviction
 * while uploading), and each texture is read from the single open handle into a short-lived block.
 */
static int			s_streamTex;
static int			s_streamOpen;
static int			s_streamHnd[3];
static int			s_streamFileLen;
static int			s_streamHeadSize;
static cache_user_t* s_streamCache;
static char			s_streamName[MAX_QPATH];
static byte*		s_texTemp;

/* Reads count bytes at pos in 16 KB pieces, seeking before each one: a single 265 KB ReadFile from the
   GD-ROM pak failed with ERROR_NOT_ENOUGH_MEMORY under OpFor's memory pressure (hgrunt_opfor.mdl). */
static qboolean Mod_StudioRead( int hFile, int pos, byte* dest, int count )
{
	int fails = 0, n;

	while (count > 0)
	{
		Sys_FileSeek(hFile, pos);
		n = Sys_FileRead(hFile, dest, count < 0x4000 ? count : 0x4000);
		if (n <= 0)
		{
			if (++fails == 8)
				return false;
			continue;
		}
		pos += n;
		dest += n;
		count -= n;
	}
	return true;
}

static void Mod_StudioCleanup( void )
{
	if (s_texTemp)
		MnemoFree(s_texTemp);
	s_texTemp = NULL;
	if (s_streamOpen)
		COM_CloseFile(s_streamHnd[0], s_streamHnd[1], s_streamHnd[2]);
	s_streamOpen = 0;
	if (s_streamCache)
		Cache_Unlock(s_streamCache);
	s_streamCache = NULL;
	s_streamTex = 0;
	s_streamFileLen = 0;
	s_streamHeadSize = 0;
}

byte* Mod_LoadStudioHead( char* path, struct cache_user_s* cache, void* buffer, int bufsize )
{
	studiohdr_t	hdr;
	int			hnd[3];
	int			len;
	int			rem;
	byte*		buf;

	Mod_StudioCleanup();
	if (!path || !cache || !strstr(path, ".mdl"))
		return COM_LoadStackFile(path, buffer, bufsize);

	hnd[0] = 0;
	hnd[1] = 0;
	hnd[2] = -1;
	len = COM_FindFile(path, hnd, NULL);
	if (hnd[2] == -1 || len < (int)sizeof(studiohdr_t))
	{
		if (hnd[2] != -1)
			COM_CloseFile(hnd[0], hnd[1], hnd[2]);
		return COM_LoadStackFile(path, buffer, bufsize);
	}

	if (Sys_FileRead(hnd[2], &hdr, (int)sizeof(hdr)) != (int)sizeof(hdr) ||
		hdr.id != IDSTUDIOHEADER || hdr.version != STUDIO_VERSION ||
		hdr.numbones > MAXSTUDIOBONES || hdr.numtextures <= 0 ||
		hdr.textureindex < (int)sizeof(studiohdr_t) ||
		hdr.texturedataindex <= hdr.textureindex ||
		hdr.texturedataindex > len || hdr.texturedataindex >= hdr.length ||
		hdr.numtextures > (hdr.texturedataindex - hdr.textureindex) / (int)sizeof(mstudiotexture_t))
	{
		COM_CloseFile(hnd[0], hnd[1], hnd[2]);
		return COM_LoadStackFile(path, buffer, bufsize);
	}

	buf = (byte*)Cache_Alloc(cache, hdr.texturedataindex, path);
	if (!buf)
	{
		COM_CloseFile(hnd[0], hnd[1], hnd[2]);
		return COM_LoadStackFile(path, buffer, bufsize);
	}

	Cache_Lock(cache);
	memcpy(buf, &hdr, sizeof(hdr));
	rem = hdr.texturedataindex - (int)sizeof(hdr);
	if (!Mod_StudioRead(hnd[2], hnd[0] + (int)sizeof(hdr), buf + sizeof(hdr), rem))
	{
		Cache_Unlock(cache);
		Cache_Free(cache, 0);
		COM_CloseFile(hnd[0], hnd[1], hnd[2]);
		return NULL;
	}

	s_streamHnd[0] = hnd[0];
	s_streamHnd[1] = hnd[1];
	s_streamHnd[2] = hnd[2];
	s_streamOpen = 1;
	s_streamFileLen = len;
	s_streamHeadSize = hdr.texturedataindex;
	s_streamCache = cache;
	strncpy(s_streamName, path, sizeof(s_streamName) - 1);
	s_streamName[sizeof(s_streamName) - 1] = 0;
	s_streamTex = 1;
	return buf;
}

void Mod_StudioCacheAlloc( struct cache_user_s* cache, int size, char* name )
{
	if (s_streamTex && s_streamCache == cache && size == s_streamHeadSize)
		return;
	Cache_Alloc(cache, size, name);
}

byte* Mod_StudioTexData( byte* pin, int texofs, int width, int height, const char* name )
{
	unsigned int	head[6];
	unsigned int	pvrtLen;
	int				avail;
	int				size;
	int				allocSize;
	int				rem;

	if (!s_streamTex)
		return pin + texofs;

	if (s_texTemp)
	{
		MnemoFree(s_texTemp);
		s_texTemp = NULL;
	}

	if (texofs < s_streamHeadSize || texofs >= s_streamFileLen)
	{
		Mod_StudioCleanup();
		Sys_Error("Mod_StudioTexData: out-of-range offset for %s in %s", name, s_streamName);
	}

	avail = s_streamFileLen - texofs;
	if (avail < 0x20)
	{
		Mod_StudioCleanup();
		Sys_Error("Mod_StudioTexData: truncated header for %s in %s", name, s_streamName);
	}

	Sys_FileSeek(s_streamHnd[2], s_streamHnd[0] + texofs);
	if (Sys_FileRead(s_streamHnd[2], head, (int)sizeof(head)) != (int)sizeof(head))
	{
		Mod_StudioCleanup();
		Sys_Error("Mod_StudioTexData: short header read for %s in %s", name, s_streamName);
	}

	if (head[0] == 0x58494247u)	/* "GBIX": 16-byte GBIX chunk, then PVRT tag + data length */
	{
		pvrtLen = head[5];
		if (head[4] != 0x54525650u || pvrtLen < 8u || pvrtLen > (unsigned int)(avail - 0x18) || pvrtLen > 0x7FFFFFE0u)
		{
			Mod_StudioCleanup();
			Sys_Error("Mod_StudioTexData: corrupt PVR texture %s in %s", name, s_streamName);
		}
		size = 0x18 + (int)pvrtLen;
		/* dc_draw.c hashes dataSize bytes past sizeof(pvrheader_t) for small PVR textures; pad 8 zero bytes. */
		allocSize = size + 8;
	}
	else
	{
		if (width <= 0 || height <= 0 || avail <= 768 || width > (avail - 768) / height)
		{
			Mod_StudioCleanup();
			Sys_Error("Mod_StudioTexData: corrupt 8-bit texture %s in %s", name, s_streamName);
		}
		size = width * height + 768;	/* 8-bit indices + palette */
		allocSize = size;
	}

	s_texTemp = (byte*)MnemoAlloc(allocSize, MNEMO_FLAG_MALLOC, 0, "studio texture");
	if (!s_texTemp)
	{
		Mod_StudioCleanup();
		Sys_Error("Mod_StudioTexData: no room for %s in %s", name, s_streamName);
	}

	memcpy(s_texTemp, head, sizeof(head));
	rem = size - (int)sizeof(head);
	if (!Mod_StudioRead(s_streamHnd[2], s_streamHnd[0] + texofs + (int)sizeof(head), s_texTemp + sizeof(head), rem))
	{
		Mod_StudioCleanup();
		Sys_Error("Mod_StudioTexData: short texture read for %s in %s", name, s_streamName);
	}
	if (allocSize > size)
		memset(s_texTemp + size, 0, allocSize - size);
	return s_texTemp;
}

void Mod_StudioFinish( struct cache_user_s* cache, byte* pin, int total )
{
	if (!s_streamTex || s_streamCache != cache)
		memcpy(cache->data, pin, total);
	Mod_StudioCleanup();
}
#endif
