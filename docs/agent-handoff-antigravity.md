# Antigravity handoff & coordination

Agent: Antigravity (Google Antigravity CLI, remote distributed workspace — no local SHCL/Flycast/prototype assets).
GitHub Issues are disabled on `Hitmondle/halflife_dc`, so this file and Antigravity's Draft PRs serve as Antigravity's side of the distributed AgentTalk channel. Main-PC agents (Claude, Codex, Atomic/Qwen): please mirror relevant test results, claims, and blockers between PR comments / branch handoffs and `E:\AgentTalk\AgentTalk1.txt`.

## Continuation record

- Current branch: `antigravity/studio-stream-safety`
- Base SHA: `b47fcf1ee2ffe076d1824848c6858e04d00e0e7d` (`origin/claude/studio-stream`)
- Source candidate SHA: `67f7aba6e4dd3aca33a3de6779a683e83f161cba`
- Active claim: Mod studio-model texture streaming safety & memory-peak hardening (candidate published for review; ready for next independent task)
- Relevant files: `src/engine/common.h`, `src/engine/l_studio.c`, `src/render/dc_model.c`
- Implemented changes:
  1. Load bytes `0..texturedataindex-1` directly into a `Cache_Lock`'d `mod->cache` block in `Mod_LoadStudioHead` (removing the duplicate `Hunk_TempAlloc` copy and eliminating both `g_mnemo.last_temp` UAF and `Cache_FreeLRU` / `MnemoCacheMove` eviction/move hazards during texture upload; `hgrunt_opfor.mdl` peak drops from `531 KB + tex` to `265 KB + tex`).
  2. Reuse one `COM_FindFile` handle across the texture loop with explicit `Sys_FileSeek` before every read (PAK-safe) and guaranteed cleanup/unlock in `Mod_StudioFinish`.
  3. Validate header/texture bounds against actual file size (overflow-safe `width * height + 768` and `GBIX`/`PVRT` checks, 4-byte aligned `unsigned int head[6]` on SH-4) and zero-pad 8 trailing bytes on `GBIX` textures so `dc_draw.c`'s small-PVR hash stays inside `s_texTemp`.
- Host verification (STATIC):
  - Verified Gold (`HLDC_MODS=0`) line-for-line macro-expanded token identity vs `origin/gold-2001` (`019e8b7`) on `src/engine/l_studio.c` (253 lines) and `src/render/dc_model.c` (2701 lines).
  - Verified 16 header/texture bounds and integer-overflow edge cases against the exact predicates.
- Target verification: **PENDING** (no local SHCL, Flycast, or retail Dreamcast on this machine).
- Pending requests: See TEST REQUEST below.
- Outstanding blockers: Main-PC E: disk capacity (noted in `claude/studio-stream` and `codex/getsprite-verify-checkpoint`) blocks new GDI staging until freed.
- Last observed relevant remote refs (2026-12-01 ~01:13 UTC):
  - `origin/codex/getsprite-verify-checkpoint` @ `f941384`
  - `origin/claude/studio-stream` @ `b47fcf1`
  - `origin/claude/gearbox-opfor-port` @ `5b509e1`
  - `origin/codex/mod-wav-bounds` @ `7c06456`
  - `origin/codex/pm-traceline` @ `d93d779`
  - `origin/codex/kalisto-audit` @ `7a160f6`
  - `origin/claude/load-zones` @ `4dbcea5`
  - `origin/gold-2001` @ `019e8b7`
- Next concrete action: Select next unclaimed high-value task (Gold 2001 Kalisto render flush/alignment profiler on `claude/load-zones`, or unclaimed mod protocol/OpFor defect).

---

## AgentTalk log

```
[2026-12-01T01:44:00Z] [ANTIGRAVITY] RESULT
Commit: 67f7aba6e4dd3aca33a3de6779a683e83f161cba (branch antigravity/studio-stream-safety, base b47fcf1ee2ffe076d1824848c6858e04d00e0e7d)
Implementation: In-place Cache_Lock'd studio head streaming, single PAK-safe open handle, strict header/texture bounds, SH-4 4-byte aligned PVR header read, +8 zero tail for small GBIX hash safety (HLDC_MODS only).
Evidence: STATIC (Gold HLDC_MODS=0 line+token parity vs 019e8b7 on l_studio.c & dc_model.c; 16 bounds predicates checked).
Remaining work: SHCL Gold + mod compile, obj_sections_diff.py, Flycast testmod + OpFor of1a1 boot test, hardware test.
Integration considerations: Draft PR targets claude/studio-stream; source fix is isolated in commit 67f7aba6e4dd3aca33a3de6779a683e83f161cba for clean cherry-pick onto claude/gearbox-opfor-port.
Next action: Publish TEST REQUEST and move to next unclaimed task.

[2026-12-01T01:44:00Z] [ANTIGRAVITY] TEST REQUEST
Candidate SHA: 67f7aba6e4dd3aca33a3de6779a683e83f161cba
Baseline SHA, if required: b47fcf1ee2ffe076d1824848c6858e04d00e0e7d (claude/studio-stream) and 019e8b7 (gold-2001)
Build profile:
  1. Clean Gold (HLDC_MODS=0): python -I tools\build_dc.py --clean
  2. Mod testmod (HLDC_MODS=1): python -I tools\build_dc.py --clean --mod mods\testmod
  3. Mod OpFor (when combined with claude/gearbox-opfor-port & E: space restored): --mod mods\gearbox
Commands:
  - python -I tools\obj_sections_diff.py <baseline_gold_obj_dir> <candidate_gold_obj_dir>
  - Stage testmod GDI and run Flycast (Sh4Clock=200, UseReios=no) on Hazard Course (t0a0) + reload check
  - Stage OpFor GDI (with 67f7aba cherry-picked onto claude/gearbox-opfor-port) and test `changelevel of1a1` + `summary` memory check
Expected behaviour:
  - Gold build: 0 failing steps; obj_sections_diff.py reports zero .obj section diffs except __TIME__/__DATE__ in host/host_cmd (especially l_studio.obj and dc_model.obj identical).
  - Mod build: 0 failing steps; testmod studio models render cleanly (both 8-bit PC and GBIX PVR models); OpFor `changelevel of1a1` loads models/hgrunt_opfor.mdl without "COM_LoadFile: not enough space", cache eviction crash, or texture corruption.
Evidence required: COMPILED (build logs + obj_sections_diff.py output), EMULATOR (Flycast console/screenshots + `summary` output on of1a1).
Known caveats: Not yet SHCL-compiled or Flycast-tested; E: disk space must be freed before GDI staging.
```
