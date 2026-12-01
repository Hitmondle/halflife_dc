# Kalisto (Mar 1999) D3D recommendations vs Half-Life DC

Source: Sebastian Wloch, Kalisto Entertainment, “Optimizing Dreamcast Microsoft Direct3D Performance” (March 1999; copies at Gamesurge/Neperos). This is a source comparison, not a performance claim. The article's under-10-to-nearly-60-fps result belongs to its demo and cannot be attributed to this engine.

Evidence level below: **static source inspection only**. No build, emulator run, or measurement was performed for this audit.

| # | Recommendation | Current implementation / evidence | Assessment |
|---|---|---|---|
| K1 | Cull objects cheaply with bounds; propagate visibility through hierarchy | World traversal uses PVS and packed frustum tests in `dc_rsurf.c`; brush entities use bounds with `R_CullBox` in `dc_rsurf.c`, and studio entities have bounds culling. `CL_LinkPacketEntities` adds packet entities to `cl_visedicts` without a frustum rejection. Opaque sprites are then drawn in `R_DrawEntitiesOnList`, and translucent sprites pass through `r_trans.c`; neither sprite path has an explicit bounds/frustum test before `R_DrawSpriteModel`. This is a candidate culling gap, not yet a measured performance defect. | World, brush, and studio culling exist; sprite frustum culling appears absent in these draw paths. Verify visual correctness and measure before adding it. |
| K2 | Cull backfaces and group coplanar surfaces | World traversal tests `SURF_PLANEBACK` against the node plane and skips back-facing surfaces (`dc_rsurf.c`). Texture chains group submissions by texture. | Per-face BSP-side culling is present; this is not Kalisto's coplanar-strip group test. |
| K3 | Subdivide large geometry / use hierarchy | BSP recursively partitions and traverses world geometry. Studio models are submitted by mesh, without an equivalent spatial subdivision. | World hierarchy already exists. Model subdivision would need profiling and a clear large-model case. |
| K4 | Prefer indexed submission; avoid triangle-list `DrawPrimitive` | All inspected accumulator submissions use `DrawIndexedPrimitive` with `D3DPT_TRIANGLELIST` (`dc_accum.c`). No `DrawPrimitive` call was found in the render submission paths. | Indexed lists are already used. Triangle strips are not used by these paths; conversion needs topology/state and timing evidence. |
| K5 | Batch by state and minimise calls | `DCV_Flush` submits accumulated geometry; state and matrix helpers flush before incompatible state changes. Capacity also forces a flush. Existing counters are high-water marks, not per-frame flush counts/reasons. | Measure flushes and triangles by reason before changing batching. |
| K6 | Prefer lit vertices over transformed-lit vertices where appropriate | World accumulator submits `D3DFVF_LVERTEX`; studio submits `D3DFVF_VERTEX` (normal-bearing vertices, including device multi-matrix skinning). No `D3DFVF_TLVERTEX` use was found. | Mixed formats fit different paths. The paper's generic LVERTEX/TLVERTEX comparison does not justify replacing the studio format. |
| K7 | Align vertex data addresses to 32 bytes | `MnemoAlloc` rounds payload sizes to 32 bytes. On 32-bit SH, `mnemo_header_t` is 32 bytes, so an aligned arena block header yields an aligned payload and subsequent block boundaries remain aligned. `DCV_AccumInit` allocates the accumulator through this allocator. | Static layout supports alignment for the arena path, but no runtime pointer/modulo check was run; pooled-allocation path should also be checked. |
| K8 | Skip near-plane clipping only when geometry cannot cross it | Accumulator defaults to `D3DDP_DONOTUPDATEEXTENTS`; `DCV_SetNoClip` adds `D3DDP_DONOTCLIP`, while `DCV_SetClipRequired` removes it. Studio bounds perform a near-plane check before choosing. | Safe use depends on every caller restoring/choosing the flag correctly. Audit all call sites and test near-plane crossings before changing flags. |
| K9 | Precompute final-format geometry and preserve render locality | World traversal rebuilds visibility/texture chains and copies selected surface vertices into the accumulator each frame. Static source geometry exists, but the final submission batch is assembled dynamically. | Candidate for profiling, not an established bottleneck. Account for map memory and dynamic lighting/visibility before caching. |
| K10 | Use the Windows CE performance viewer to separate CPU, D3D and frame time | The source has a profile-meter overlay in `mnemo.c`; it does not itself provide the article's device performance bars. | Use the project meter/timing instrumentation where available; no measured CPU/D3D breakdown is available in this audit. |

## Next evidence needed

1. Build and run an instrumented render configuration; count accumulator flushes by cause, triangles per flush, and clip/no-clip submissions.
2. Check accumulator and pooled vertex payload addresses modulo 32 at runtime.
3. Exercise objects crossing the near plane and review all clip-flag call sites.
4. Use measurements to decide whether batching or precomputed geometry merits implementation.
5. Keep physical hardware compatibility separate from emulator evidence.
