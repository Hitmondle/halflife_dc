// cmodel.c -- model loading

#include "quakedef.h"
#include "console.h"
#include "common.h"
#include "cmodel.h"

byte*		gPAS;
byte*		gPVS;
int			gPVSRowBytes;

byte		mod_novis[MAX_MAP_LEAFS / 8];

/*
===============================================================================

PVS / PAS

===============================================================================
*/


void Mod_Init( void )
{
#if !defined ( GLQUAKE )
	SW_Mod_Init();
#endif
	memset(mod_novis, 255, sizeof(mod_novis));
}


/*
===================
Mod_DecompressVis
===================
*/
byte* Mod_DecompressVis( byte* in, model_t* model )
{
	static byte	decompressed[MAX_MAP_LEAFS / 8];
	int			row;

	row = (model->numleafs + 7) >> 3;

	if (!in)
		return mod_novis;

	CM_DecompressPVS(in, decompressed, row);
	return decompressed;
}

byte* Mod_LeafPVS( mleaf_t* leaf, model_t* model )
{
	if (leaf == model->leafs)
		return mod_novis;

	if (gPVS)
	{
		int			leafnum = leaf - model->leafs;
		return CM_LeafPVS(leafnum);
	}

	return Mod_DecompressVis(leaf->compressed_vis, model);
}

void CM_DecompressPVS( byte* in, byte* decompressed, int byteCount )
{
	int			c;
	byte*		out;
	byte*		end;

	if (!in)
	{
		// no vis info, so make all visible
		memcpy(decompressed, mod_novis, byteCount);
		return;
	}

	out = decompressed;
	end = decompressed + byteCount;
	do
	{
		if (*in)
		{
			*out++ = *in++;
		}
		else
		{
			c = in[1];
			in += 2;
#if HLDC_PERF
			if (c)
			{
				memset(out, 0, c);
				out += c;
			}
#else
			while (c)
			{
				*out++ = 0;
				c--;
			}
#endif
		}
	} while (out < end);
}


byte* CM_LeafPVS( int leafnum )
{
	if (!gPVS)
		return mod_novis;

	return gPVS + gPVSRowBytes * leafnum;
}


byte* CM_LeafPAS( int leafnum )
{
	if (!gPAS)
		return mod_novis;

	return gPAS + gPVSRowBytes * leafnum;
}


void CM_FreePAS( void )
{
	if (gPVS)
		free(gPVS);

	if (gPAS)
		free(gPAS);

	gPVS = NULL;
	gPAS = NULL;
}

/*
===================
CM_CalcPAS

Build a potential audible set.
===================
*/
void CM_CalcPAS( model_t* pModel )
{
	int			rowwords;
	int			actualRowBytes;
#if HLDC_PERF
	int			i, j, l;
	int			num;
	unsigned int* dest;
	const unsigned int* src;
	byte*		scan;
	int			count;
#else
	int			i, j, k, l;
	int			index;
	int			num;
	int			bitbyte;
	unsigned int* dest, * src;
	byte*		scan;
	int			count, vcount, acount;
#endif

	CM_FreePAS();

	// Calculate memory: matrix of each to each leaf visibility
	num = (pModel->numleafs + 7) >> 3;
	count = pModel->numleafs + 1;
	actualRowBytes = (num + 3) & 0xFFFFFFFC;	// 4-byte align
	rowwords = actualRowBytes >> 2;
	gPVSRowBytes = actualRowBytes;

	// Alloc PVS
#if !HLDC_PERF
#line 158
#endif
	gPVS = (byte*)calloc(gPVSRowBytes, count);

	// Decompress visibility data
	scan = gPVS;
#if HLDC_PERF
	for (i = 0; i < count; i++, scan += gPVSRowBytes)
	{
		byte* in = pModel->leafs[i].compressed_vis;
		if (!in)
		{
			memcpy(scan, mod_novis, num);
		}
		else
		{
			byte* out = scan;
			byte* end = scan + num;
			do
			{
				if (*in)
				{
					*out++ = *in++;
				}
				else
				{
					out += in[1];
					in += 2;
				}
			} while (out < end);
		}
	}

	// Alloc PAS
	gPAS = (byte*)calloc(gPVSRowBytes, count);

	// Build PAS (32-bit word scan skips empty leaf groups; dead vcount/acount loops omitted)
	scan = gPVS;
	dest = (unsigned int*)gPAS;
	for (i = 0; i < count; i++, scan += gPVSRowBytes, dest += rowwords)
	{
		const unsigned int* scanWords = (const unsigned int*)scan;
		memcpy(dest, scan, gPVSRowBytes);

		for (j = 0; j < rowwords; j++)
		{
			unsigned int word = scanWords[j];
			int base;
			if (!word)
				continue;

			base = (j << 5) + 1;
			do
			{
				unsigned int b = word & 0xFFu;
				if (b)
				{
					int idx = base;
					do
					{
						if ((b & 1u) && idx < count)
						{
							src = (const unsigned int*)&gPVS[idx * gPVSRowBytes];
							for (l = 0; l < rowwords; l++)
								dest[l] |= src[l];
						}
						b >>= 1;
						idx++;
					} while (b);
				}
				word >>= 8;
				base += 8;
			} while (word);
		}
	}
#else
	vcount = 0;
	for (i = 0; i < count; i++, scan += gPVSRowBytes)
	{
		CM_DecompressPVS(pModel->leafs[i].compressed_vis, scan, num);

		if (i == 0)
			continue;

		for (j = 0; j < count; j++)
		{
			if (scan[j >> 3] & (1 << (j & 7)))
			{
				vcount++;
			}
		}
	}

	// Alloc PAS
#if !HLDC_PERF
#line 180
#endif
	gPAS = (byte*)calloc(gPVSRowBytes, count);

	// Build PAS
	acount = 0;
	scan = gPVS;
	dest = (unsigned int*)gPAS;
	for (i = 0; i < count; i++, scan += gPVSRowBytes, dest += rowwords)
	{
		memcpy(dest, scan, gPVSRowBytes);

		for (j = 0; j < gPVSRowBytes; j++)	// bytes
		{
			bitbyte = scan[j];
			if (bitbyte == 0)
				continue;

			for (k = 0; k < 8; k++)			// bits
			{
				if (!(bitbyte & (1 << k)))
					continue;

				index = j * 8 + k + 1;		// bit index
				if (index <= 0 || index >= count)
					continue;

				src = (unsigned int*)&gPVS[index * gPVSRowBytes];
				for (l = 0; l < rowwords; l++)
				{
					dest[l] |= src[l];
				}
			}
		}

		if (i == 0)
			continue;

		for (j = 0; j < count; j++)
		{
			if (((byte*)dest)[j >> 3] & (1 << (j & 7)))
				acount++;
		}
	}
#endif
}

/*
=============
CM_HeadnodeVisible

Returns true if any leaf under headnode has a cluster that
is potentially visible
=============
*/
qboolean CM_HeadnodeVisible( mnode_t* node, byte* visbits )
{
	int			leafnum;
	mleaf_t*	leaf;

	if (!node)
		return FALSE;

	if (node->contents == CONTENTS_SOLID)
		return FALSE;

	// add an efrag if the node is a leaf
	if (node->contents < 0)
	{
		leaf = (mleaf_t*)node;
		leafnum = (leaf - sv.worldmodel->leafs) - 1;

		if (visbits[leafnum >> 3] & (1 << (leafnum & 7)))
			return TRUE;
		return FALSE;
	}

	if (CM_HeadnodeVisible(node->children[0], visbits))
		return TRUE;

	return CM_HeadnodeVisible(node->children[1], visbits);
}