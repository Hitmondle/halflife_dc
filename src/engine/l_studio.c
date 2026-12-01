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

	Cache_Alloc(&mod->cache, total, mod->name);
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

	STUDIO_TEXDONE(); memcpy(mod->cache.data, pin, total);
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

	Cache_Alloc(&mod->cache, total, mod->name);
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

	STUDIO_TEXDONE(); memcpy(mod->cache.data, pin, total);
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
 * "not enough space for models/hgrunt_opfor.mdl"). Only the part before texturedataindex is loaded
 * (it is all the cache keeps); each texture is read on its own into a short-lived block and uploaded.
 */
static int		s_streamTex;
static char		s_streamName[MAX_QPATH];
static byte*	s_texTemp;

byte* Mod_LoadStudioHead( char* path, void* buffer, int bufsize )
{
	studiohdr_t	hdr;
	byte*		buf;

	s_streamTex = 0;
	memset(&hdr, 0, sizeof(hdr));
	if (strstr(path, ".mdl") && strlen(path) < sizeof(s_streamName))
		COM_LoadFileChunk(path, (byte*)&hdr, 0, sizeof(hdr));	/* short or missing file: stays zero */

	if (hdr.id != IDSTUDIOHEADER || hdr.version != STUDIO_VERSION || hdr.numtextures <= 0 || !hdr.textureindex ||
		hdr.texturedataindex <= hdr.textureindex || hdr.texturedataindex >= hdr.length)
		return COM_LoadStackFile(path, buffer, bufsize);

	buf = (byte*)Hunk_TempAlloc(hdr.texturedataindex + 1);
	if (!buf)
		return COM_LoadStackFile(path, buffer, bufsize);
	COM_LoadFileChunk(path, buf, 0, hdr.texturedataindex);
	buf[hdr.texturedataindex] = 0;
	strcpy(s_streamName, path);
	s_streamTex = 1;
	return buf;
}

byte* Mod_StudioTexData( byte* pin, int texofs, int width, int height, const char* name )
{
	byte	head[0x18];
	int		size;

	if (!s_streamTex)
		return pin + texofs;

	Mod_StudioTexDone();
	s_streamTex = 1;
	memset(head, 0, sizeof(head));
	COM_LoadFileChunk(s_streamName, head, texofs, sizeof(head));
	if (*(int*)head == 0x58494247)	/* "GBIX": 16-byte GBIX chunk, then PVRT tag + data length */
		size = 0x18 + *(int*)(head + 0x14);
	else
		size = width * height + 256 * 3;	/* 8-bit indices + palette */

	s_texTemp = (byte*)MnemoAlloc(size, MNEMO_FLAG_MALLOC, 0, "studio texture");
	if (!s_texTemp)
		Sys_Error("Mod_StudioTexData: no room for %s in %s", name, s_streamName);
	COM_LoadFileChunk(s_streamName, s_texTemp, texofs, size);
	return s_texTemp;
}

void Mod_StudioTexDone( void )
{
	if (s_texTemp)
		MnemoFree(s_texTemp);
	s_texTemp = NULL;
	s_streamTex = 0;
}
#endif
