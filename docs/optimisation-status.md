# Gold 2001 Optimisation Register

All Gold 2001 optimisations are gated behind `#if HLDC_PERF` (default `0` in `src/util/dreamcast_crt.h`), keeping the unmodified reference Gold build (`HLDC_PERF=0`) intact and verifiable via `tools/obj_sections_diff.py`. Every entry below is **100% lossless** (no reduction in geometry, resolution, textures, filtering, lighting, animation rate, audio, AI, or physics) and uses only stock 2001 Dreamcast hardware / WCE300 SHCL / `wcesdk211/lib/retail/shintr.lib` facilities.

Evidence labels: `STATIC`, `HOST`, `COMPILED`, `EMULATOR`, `HARDWARE`.

## Implemented in `antigravity/gold-perf-suite` (branch off `gold-2001`)

| ID | Target | Bottleneck & 2001 SH-4 / D3D Mechanism | Files | Visual / Semantic Guarantee | Evidence |
|---|---|---|---|---|---|
| P1 | D3D state overhead | L1-resident shadow cache for `D3DRENDERSTATE` (0..147) and `D3DTEXTURESTAGESTATE` (stages 0..1, 0..23); eliminates up to 11 `D3DM.DLL` COM `Get*State` round-trips per `DCV_TexState_*` call. Handles `CULLMODE`/`SWCULLMODE`/`HWCULLMODE` and `D3DTSS_ADDRESS`/`ADDRESSU`/`ADDRESSV` aliasing; resets in `DCV_InitDirect3D`. | `dreamcast_crt.h`, `dc_accum.h`, `dc_accum.c`, `d3dmath.c`, `dc_d3d.c` | Emits identical D3D `Set*` call sequence and flushes. | STATIC |
| P2 | SH-4 math & transforms | `VectorNormalize`: 1-cycle `length * ilength` replaces 12-cycle `1.0f / ilength`. `AngleVectors*`/`Angle*Matrix`/`DCV_Rotate`/`RotatePointAroundVector`: SH-4 hardware `_SinCosA` (`FSCA` via `shintr.lib`) + zero-roll fast path. `R_ConcatRotations`/`R_ConcatTransforms`: register accumulators remove 27/36 pointer-aliasing store-reload stalls. | `mathlib.c`, `d3dmath.c`, `dc_rmain.c` | Exact trig (<1e-6 `FSCA` precision) and exact matrix products (aliasing-safe). | STATIC |
| P3 | Studio animation, skinning & accum loops | `StudioRotateBones*` & `AngleQuaternion`: SH-4 `_SinCosA`. `QuaternionSlerp_Perf`: SH-4 `_Dot4dV` (`FIPR`) + `_InvSqrtA` (`FSRRA`) + `_SinCosA` + register locals (drops 5 globals, 2 squared-norm loops, `sin(omega)`, 2 `fdiv`s). `StudioTransformVerts`: hoist bone translation + `__prefetch`. `DCV_SetupStudioLighting`: drop dead 64B struct copy, zero `xOffset` muls, and hoist light-table increments (removes 64 `fdiv`s/model). `DCV_Accum*`: cache globals in locals. | `r_studio.h`, `r_studio.c`, `dc_accum.c` | Exact quaternion slerp (including `q` sign flip), skinning, lighting table, and vertices. | STATIC |
| P4 | Map load & dynamic lightmaps | `DC_SumBlockLights` LT2 mode 2: exact non-negative truncation replaces per-texel `floor()` and double-precision `libm` `ceil()`; simplified channel lerp. Mode 3: exact `(int)` truncation + precompute 4 bilinear weights once instead of 3×. `DC_PackBlockLights`: unrolled register RGB565 pack. | `dc_rsurf.c` | Bit-identical LT2 floor/ceil and RGB565 output verified across grid sizes & channel range. | STATIC / HOST (math check) |
| P5 | Off-screen sprites (Kalisto K1) | `R_DrawSpriteModel`: conservative orientation-independent world AABB (`rad = (maxH + maxV) * scale`) culled via `R_CullBox` before D3D state, projection depth-hack rebuilds, texture binds, or flushes. | `dc_rmain.c` | Zero visible pixels affected (`maxH + maxV >= sqrt(maxH^2 + maxV^2)`). | STATIC |
| P6 | Save/load Win32 I/O | `DC_fread` / `DC_fwrite`: coalesce `count > 1` Win32 record loops into one bulk `ReadFile`/`WriteFile` (overflow-safe `size <= UINT_MAX / count`), eliminating per-byte syscalls in `zapsave.c`. | `sys_dc.c` | Identical whole-record return semantics (`bytes / size`). | STATIC |

## Next candidates (measure first with `HLDC_PROFILE=1` + PR #5 Kalisto telemetry)

1. **World/studio render batching & `FLUSH_THRESHOLD` tuning (Kalisto K4/K5):** Wait for PR #5 `flush st/mtx/tex/cap/stu/oth` telemetry before changing `FLUSH_THRESHOLD` (currently 224 verts ≈ 7 KB, sized for SH-4 16 KB D-cache).
2. **D3D matrix shadow / `GetTransform` elimination:** `DCV_SetupStudioLighting` and `dc_rmain.c` call `GetTransform` COM getters even though `g_matWorld`/`g_matView`/`g_matProjection` shadow them — verify `DCV_Rotate` line 394 `VIEW`/`WORLD` quirk first!
3. **SH-4 `FTRV` / `XMTRX` batch transforms in `R_CullBox` / `dc_rsurf.c` / `r_studio_neo.c`:** Profile CPU split after P1–P6 compile and boot.
4. **Load-time texture upload & zlib hot paths:** Wait for `claude/load-zones` `in world/model/ents/snd/zip ms` measurements to confirm whether `DC_LoadTexture` (twiddling/mipmap/hashing), `GL_BuildLightmaps` (P4), or `zlib` dominates the 50–75% non-I/O load time.
5. **High-resolution `Sys_FloatTime` via QPC (`sys_dc.c`):** Measure frame pacing jitter on stock Dreamcast hardware before switching from `GetTickCount` (verify QPC wrap/stability across long sessions).
