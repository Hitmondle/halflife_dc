# Kalisto (Mar 1999) D3D recommendations vs Half-Life DC

Source: Sebastian Wloch, Kalisto Entertainment, "Optimizing Dreamcast Microsoft Direct3D Performance",
March 1999 (gamesurge.com technical pages; neperos.com copy, same text). The checklist is paraphrased.
The article reports one demo going from under 10 fps to close to 60 fps. It gives no gain per technique,
so none of that should be expected to carry over to Half-Life.

Evidence level for every row: **static source reading only** (no build yet).

| # | Recommendation | HL DC today | Status |
|---|---|---|---|
| K1 | Cull groups/objects cheaply (bounding sphere/box, inherit inside/outside to children) | BSP/PVS + node frustum tests (GoldSrc `R_RecursiveWorldNode`); per-entity bbox culling — to confirm in `dc_rmain.c`/`dc_rsurf.c` | To check |
| K2 | Group backface cull for coplanar strips | GoldSrc already culls world surfaces per plane (`SURF_PLANEBACK` dot test) | Likely already done; confirm |
| K3 | Split huge objects / hierarchical subdivision | BSP already does this for the world; studio models not subdivided | N/A for world; low value for models |
| K4 | Prefer `DrawIndexedPrimitive` (SDK strips internally); avoid `DrawPrimitive` + list | Every submission goes through `dc_accum.c`/`.h` (8 sites), all `DrawIndexedPrimitive` + `D3DPT_TRIANGLELIST` | Already done |
| K5 | Big batches, few calls; group by state and matrix; pre-sort, no runtime sort | Accumulator batches triangles until a state change forces a flush. Flush count and reasons per frame not yet measured | **Measure first** (flush counter) |
| K6 | LVERTEX generally beats TLVERTEX; use TL for screen space and skinned meshes | World/sprites use `D3DFVF_LVERTEX`; some paths `D3DFVF_VERTEX` (normals, D3D lighting) in `dc_accum.c:104,128`; studio path to check (`r_studio_neo.c`) | To check |
| K7 | Align vertex data to 32 bytes (else SDK copies) | `MnemoAlloc` rounds sizes to 32 (`mnemo.c:71`). Payload *address* alignment depends on header size and arena base. Vertices are appended at `g_pAccumVerts[g_nAccumVertCount]`, so each flush's start address = base + count×32 for 32-byte LVERTEX | Verify at runtime (assert/log) |
| K8 | `DONOTCLIP` when object can't touch near plane | Accumulator flushes use `D3DDP_DONOTUPDATEEXTENTS \| D3DDP_DONOTCLIP` (`dc_accum.c:405`). Need to find where clipping is turned back on and on what test | To check |
| K9 | Precompute final-format primitives; store in render order | World surfaces seem to be rebuilt into the accumulator every frame. Candidate: prebuilt static index/vertex runs per surface chain | **Candidate** (measure first) |
| K10 | Use WinCE performance viewer (app / D3D / HW bars) | The Dreamcast Tool performance viewer needs dev hardware. The engine has its own `profilemeter` overlay in `mnemo.c` | Use the in-engine meter + add timing |

## Next steps
1. Instrumented build: count accumulator flushes per frame by reason, triangles per flush, and how often clipping is on.
2. Check alignment at runtime (K7).
3. Decide on K5 and K9 from the measurements.
