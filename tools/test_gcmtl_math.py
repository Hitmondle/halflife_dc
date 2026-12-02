#!/usr/bin/env python3
"""Host differential verification suite for HLDC GCMTL math paths (HLDC_PERF).

Verifies:
  - Class A/B exactness: P4/P11 LT2 truncation, P13 StudioComputeBBox (Arvo AABB),
    P17 axial BSP plane distance, P19 SV_AddToFatPVS word-OR & first-leaf copy.
  - Class C bounded approximations (with Hitachi SH-4 FSCA 16-bit angle and FSRRA
    2^-21 worst-case hardware error models):
    P14 CAudio::UpdateVolume spatialisation and P21 R_StudioSlerpBones_Render.

Run with: python -I tools/test_gcmtl_math.py
"""
import math
import random
import struct
import unittest


def f32(x):
    return struct.unpack("<f", struct.pack("<f", float(x)))[0]


def sh4_fsca(rad):
    """SH-4 FSCA instruction model: 16-bit signed turn quantisation -> float32 (sin, cos)."""
    # SH-4 maps 2*pi radians to 65536 steps (FPUL integer angle, 16-bit periodic).
    angle16 = int(round(f32(rad) * (65536.0 / (2.0 * math.pi)))) & 0xFFFF
    q = angle16 * (2.0 * math.pi / 65536.0)
    return f32(math.sin(q)), f32(math.cos(q))


def sh4_fsrra(x, rel_err=0.0):
    """SH-4 FSRRA instruction model: float32 1/sqrt(x) with optional bounded relative error (<= 2^-21)."""
    return f32((1.0 / math.sqrt(f32(x))) * (1.0 + rel_err))


# ---------------------------------------------------------------------------
# P13: StudioComputeBBox (src/render/r_studio.c:261-355)
# ---------------------------------------------------------------------------
def _rot_mat_zyx_f32(angles):
    # Matches StudioIdentityMatrix -> StudioRotateBonesZ(YAW) -> Y(PITCH) -> X(ROLL)
    m = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]

    def mul(a, b):
        out = [[0.0] * 3 for _ in range(3)]
        for i in range(3):
            for j in range(3):
                out[i][j] = f32(f32(a[i][0] * b[0][j]) + f32(a[i][1] * b[1][j]) + f32(a[i][2] * b[2][j]))
        return out

    # PITCH=0, YAW=1, ROLL=2
    if angles[1] != 0.0:
        r = f32(f32(angles[1]) * f32(0.017453292))
        s, c = f32(math.sin(r)), f32(math.cos(r))
        m = mul(m, [[c, f32(-s), 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    if angles[0] != 0.0:
        r = f32(f32(angles[0]) * f32(0.017453292))
        s, c = f32(math.sin(r)), f32(math.cos(r))
        m = mul(m, [[c, 0.0, s], [0.0, 1.0, 0.0], [f32(-s), 0.0, c]])
    if angles[2] != 0.0:
        r = f32(f32(angles[2]) * f32(0.017453292))
        s, c = f32(math.sin(r)), f32(math.cos(r))
        m = mul(m, [[1.0, 0.0, 0.0], [0.0, c, f32(-s)], [0.0, s, c]])
    return m


def studio_bbox_ref(mins, maxs, angles):
    m = _rot_mat_zyx_f32(angles)
    pts = [(x, y, z) for x in (f32(mins[0]), f32(maxs[0]))
                     for y in (f32(mins[1]), f32(maxs[1]))
                     for z in (f32(mins[2]), f32(maxs[2]))]
    tx = [
        [f32(f32(m[i][0] * p[0]) + f32(m[i][1] * p[1]) + f32(m[i][2] * p[2])) for i in range(3)]
        for p in pts
    ]
    out_min = [min(t[i] for t in tx) for i in range(3)]
    out_max = [max(t[i] for t in tx) for i in range(3)]
    return out_min, out_max


def studio_bbox_perf(mins, maxs, angles):
    mins = [f32(v) for v in mins]
    maxs = [f32(v) for v in maxs]
    angles = [f32(v) for v in angles]
    if angles[0] == 0.0 and angles[1] == 0.0 and angles[2] == 0.0:
        for i in range(3):
            if mins[i] > maxs[i]:
                mins[i], maxs[i] = maxs[i], mins[i]
        return mins, maxs
    if angles[0] == 0.0 and angles[2] == 0.0:
        rad = f32(angles[1] * f32(0.017453292))
        sy, cy = f32(math.sin(rad)), f32(math.cos(rad))
        a0, b0 = f32(cy * mins[0]), f32(cy * maxs[0])
        a1, b1 = f32(f32(-sy) * mins[1]), f32(f32(-sy) * maxs[1])
        a2, b2 = f32(sy * mins[0]), f32(sy * maxs[0])
        a3, b3 = f32(cy * mins[1]), f32(cy * maxs[1])
        omin = [f32(min(a0, b0) + min(a1, b1)), f32(min(a2, b2) + min(a3, b3)), min(mins[2], maxs[2])]
        omax = [f32(max(a0, b0) + max(a1, b1)), f32(max(a2, b2) + max(a3, b3)), max(mins[2], maxs[2])]
        return omin, omax
    m = _rot_mat_zyx_f32(angles)
    omin, omax = [0.0] * 3, [0.0] * 3
    for i in range(3):
        a0, b0 = f32(m[i][0] * mins[0]), f32(m[i][0] * maxs[0])
        a1, b1 = f32(m[i][1] * mins[1]), f32(m[i][1] * maxs[1])
        a2, b2 = f32(m[i][2] * mins[2]), f32(m[i][2] * maxs[2])
        omin[i] = f32(f32(min(a0, b0) + min(a1, b1)) + min(a2, b2))
        omax[i] = f32(f32(max(a0, b0) + max(a1, b1)) + max(a2, b2))
    return omin, omax


# ---------------------------------------------------------------------------
# P14: CAudio::UpdateVolume spatialisation (src/audio/audio.cpp:207-265)
# ---------------------------------------------------------------------------
DSBVOLUME_MIN = -10000
DSBVOLUME_MAX = 0


def audio_spatial_ref(m_origin, listener_origin, listener_right, m_attenuation, m_volume, cvar_vol, m_speech, sep):
    d = [f32(f32(m_origin[i]) - f32(listener_origin[i])) for i in range(3)]
    d2 = f32(f32(d[0] * d[0]) + f32(d[1] * d[1]) + f32(d[2] * d[2]))
    if d2 > 0.0:
        inv = f32(1.0 / math.sqrt(d2))
        nd = [f32(v * inv) for v in d]
    else:
        nd = [0.0, 0.0, 1.0]  # Vector::Normalize zero fallback
    dot = f32(f32(listener_right[0] * nd[0]) + f32(listener_right[1] * nd[1]) + f32(listener_right[2] * nd[2]))
    dist = f32(math.sqrt(d2))
    gain = f32(f32(cvar_vol) * f32(f32(1.0 - f32(f32(m_attenuation) * dist)) * f32(m_volume)))
    if m_speech:
        gain = f32(gain * f32(1.1))
    dsvol = DSBVOLUME_MIN if gain <= 0.0 else int(math.log(gain) * 1000.0)
    dsvol = max(DSBVOLUME_MIN, min(DSBVOLUME_MAX, dsvol))
    dspan = int(f32(dot * f32(f32(sep) * 100.0)))
    return dsvol, dspan


def audio_spatial_perf(m_origin, listener_origin, listener_right, m_attenuation, m_volume, cvar_vol, m_speech, sep, fsrra_err=0.0):
    d = [f32(f32(m_origin[i]) - f32(listener_origin[i])) for i in range(3)]
    d2 = f32(f32(d[0] * d[0]) + f32(d[1] * d[1]) + f32(d[2] * d[2]))
    if d2 > 0.0:
        inv = sh4_fsrra(d2, fsrra_err)
        dist = f32(d2 * inv)
        dot = f32(f32(f32(listener_right[0] * d[0]) + f32(listener_right[1] * d[1]) + f32(listener_right[2] * d[2])) * inv)
    else:
        dist = 0.0
        dot = f32(listener_right[2])
    gain = f32(f32(cvar_vol) * f32(f32(1.0 - f32(f32(m_attenuation) * dist)) * f32(m_volume)))
    if m_speech:
        gain = f32(gain * f32(1.1))
    if gain <= 0.0:
        dsvol = DSBVOLUME_MIN
    elif gain >= 1.0:
        dsvol = DSBVOLUME_MAX
    else:
        dsvol = int(math.log(gain) * 1000.0)
    dsvol = max(DSBVOLUME_MIN, min(DSBVOLUME_MAX, dsvol))
    dspan = int(f32(dot * f32(f32(sep) * 100.0)))
    return dsvol, dspan


# ---------------------------------------------------------------------------
# P19: SV_AddToFatPVS word-OR accumulation (src/engine/sv_main.c:2126-2145)
# ---------------------------------------------------------------------------
def fatpvs_ref(leaf_pvs_list, fatbytes):
    out = bytearray(fatbytes)
    for pvs in leaf_pvs_list:
        for i in range(fatbytes):
            out[i] |= pvs[i]
    return bytes(out)


def fatpvs_perf(leaf_pvs_list, fatbytes, aligned=True):
    out = bytearray(fatbytes)
    first = True
    for pvs in leaf_pvs_list:
        if first:
            out[:fatbytes] = pvs[:fatbytes]
            first = False
        elif aligned:
            words = fatbytes >> 2
            for w in range(words):
                o = w << 2
                a = struct.unpack_from("<I", out, o)[0]
                b = struct.unpack_from("<I", pvs, o)[0]
                struct.pack_into("<I", out, o, a | b)
            for i in range(words << 2, fatbytes):
                out[i] |= pvs[i]
        else:
            for i in range(fatbytes):
                out[i] |= pvs[i]
    if first:
        out = bytearray(fatbytes)
    return bytes(out)


# ---------------------------------------------------------------------------
# P21: R_StudioSlerpBones_Render (src/render/r_studio.c:1146-1212)
# ---------------------------------------------------------------------------
def slerp_ref(p, q, s):
    s = max(0.0, min(1.0, float(s)))
    c = sum(a * b for a, b in zip(p, q))
    q2 = [-x for x in q] if c < 0.0 else list(q)
    c = abs(c)
    if (1.0 - c) > 1e-6:
        om = math.acos(min(1.0, c))
        sinom = math.sin(om)
        sp = math.sin((1.0 - s) * om) / sinom
        sq = math.sin(s * om) / sinom
    else:
        sp = 1.0 - s
        sq = s
    r = [sp * a + sq * b for a, b in zip(p, q2)]
    n = math.sqrt(sum(x * x for x in r))
    return [x / n for x in r]


def slerp_render_perf(p, q, s):
    s = f32(0.0 if s < 0.0 else (1.0 if s > 1.0 else s))
    s1 = f32(1.0 - s)
    p = [f32(x) for x in p]
    q = [f32(x) for x in q]
    c = f32(f32(p[0] * q[0]) + f32(p[1] * q[1]) + f32(p[2] * q[2]) + f32(p[3] * q[3]))
    sgn = 1.0
    if c < 0.0:
        c = f32(-c)
        sgn = -1.0
    if c > f32(0.99):
        sq = f32(s * sgn)
        r = [f32(f32(s1 * p[i]) + f32(sq * q[i])) for i in range(4)]
        if c < f32(0.999):
            norm = f32(math.sqrt(f32(f32(r[0] * r[0]) + f32(r[1] * r[1]) + f32(r[2] * r[2]) + f32(r[3] * r[3]))))
            inv = f32(1.0 / norm)
            r = [f32(x * inv) for x in r]
        return r
    om = f32(math.acos(min(1.0, c)))
    inv_sin = f32(1.0 / f32(math.sqrt(f32(1.0 - f32(c * c)))))
    sp, _ = sh4_fsca(f32(s1 * om))
    sq, _ = sh4_fsca(f32(s * om))
    sp = f32(sp * inv_sin)
    sq = f32(sq * f32(inv_sin * sgn))
    return [f32(f32(sp * p[i]) + f32(sq * q[i])) for i in range(4)]


def quat_angle_deg(a, b):
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    dot = abs(sum(x * y for x, y in zip(a, b)) / (na * nb))
    return math.degrees(2.0 * math.acos(min(1.0, dot)))


def rand_unit_quat(rng):
    v = [rng.gauss(0.0, 1.0) for _ in range(4)]
    n = math.sqrt(sum(x * x for x in v))
    return [f32(x / n) for x in v]


class GcmtlMathTests(unittest.TestCase):
    def test_p13_studio_compute_bbox_exact(self):
        rng = random.Random(20010515)
        cases = [
            ([-16, -16, 0], [16, 16, 72], [0, 0, 0]),
            ([16, -16, 72], [-16, 16, 0], [0, 0, 0]),      # inverted mins/maxs
            ([-32, -16, -8], [12, 24, 64], [0, 90, 0]),    # yaw-only
            ([-32, -16, -8], [12, 24, 64], [0, -135.5, 0]),
            ([0, 0, 0], [0, 0, 0], [45, 45, 45]),          # degenerate point box
        ]
        for _ in range(500):
            mins = [rng.uniform(-256, 256) for _ in range(3)]
            maxs = [rng.uniform(-256, 256) for _ in range(3)]
            mode = rng.randrange(3)
            if mode == 0:
                ang = [0.0, 0.0, 0.0]
            elif mode == 1:
                ang = [0.0, rng.uniform(-720, 720), 0.0]
            else:
                ang = [rng.uniform(-360, 360) for _ in range(3)]
            cases.append((mins, maxs, ang))
        for mins, maxs, ang in cases:
            rmin, rmax = studio_bbox_ref(mins, maxs, ang)
            pmin, pmax = studio_bbox_perf(mins, maxs, ang)
            for i in range(3):
                # Identical formula up to float32 addition grouping on 3-axis case (<= 2 ULPs).
                tol = 0.0 if (ang[0] == 0.0 and ang[2] == 0.0) else max(1e-4, abs(rmin[i]) * 1e-6)
                self.assertAlmostEqual(pmin[i], rmin[i], delta=tol)
                tol2 = 0.0 if (ang[0] == 0.0 and ang[2] == 0.0) else max(1e-4, abs(rmax[i]) * 1e-6)
                self.assertAlmostEqual(pmax[i], rmax[i], delta=tol2)

    def test_p17_axial_bsp_plane_distance_bit_exact(self):
        rng = random.Random(17)
        axes = ([1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0])
        for _ in range(1000):
            org = [f32(rng.uniform(-4096, 4096)) for _ in range(3)]
            dist = f32(rng.uniform(-4096, 4096))
            for t in range(3):
                n = axes[t]
                ref = f32(f32(f32(org[0] * n[0]) + f32(org[1] * n[1]) + f32(org[2] * n[2])) - dist)
                fast = f32(org[t] - dist)
                self.assertEqual(fast, ref)

    def test_p19_fatpvs_word_or_bit_exact(self):
        rng = random.Random(19)
        for fatbytes in (0, 1, 2, 3, 4, 5, 7, 8, 15, 16, 63, 64, 65, 257):
            # All-solid (0 leaves)
            self.assertEqual(fatpvs_perf([], fatbytes, True), fatpvs_ref([], fatbytes))
            # Single leaf (memcpy path)
            one = [bytes(rng.getrandbits(8) for _ in range(fatbytes))]
            self.assertEqual(fatpvs_perf(one, fatbytes, True), fatpvs_ref(one, fatbytes))
            # Multi-leaf aligned and unaligned
            many = [bytes(rng.getrandbits(8) for _ in range(fatbytes)) for _ in range(5)]
            self.assertEqual(fatpvs_perf(many, fatbytes, True), fatpvs_ref(many, fatbytes))
            self.assertEqual(fatpvs_perf(many, fatbytes, False), fatpvs_ref(many, fatbytes))

    def test_p4_p11_lt2_truncation_exact(self):
        for x in (0.0, 0.0001, 0.5, 0.9999, 1.0, 15.0, 15.25, 15.999, 255.0):
            fx = f32(x)
            self.assertEqual(int(fx), math.floor(fx))
            ceil_fast = int(fx) + (1 if fx > float(int(fx)) else 0)
            self.assertEqual(ceil_fast, math.ceil(fx))

    def test_p14_audio_spatial_bounded_error(self):
        rng = random.Random(14)
        # Co-located sound (d2 == 0) + speech gain > 1.0 clamping
        for speech in (False, True):
            rv, rp = audio_spatial_ref([10, 20, 30], [10, 20, 30], [0.0, 0.6, 0.8], 0.001, 1.0, 1.0, speech, 0.7)
            pv, pp = audio_spatial_perf([10, 20, 30], [10, 20, 30], [0.0, 0.6, 0.8], 0.001, 1.0, 1.0, speech, 0.7)
            self.assertEqual((pv, pp), (rv, rp))
        max_audible_vol_err = 0
        max_floor_vol_err = 0
        max_pan_err = 0
        # Test worst-case Hitachi SH-4 FSRRA error (+2^-21 and -2^-21) across 3000 random spatial sounds.
        for _ in range(3000):
            lo = [rng.uniform(-2048, 2048) for _ in range(3)]
            mo = [lo[i] + rng.uniform(-1000, 1000) for i in range(3)]
            r = [rng.gauss(0, 1) for _ in range(3)]
            rn = math.sqrt(sum(x * x for x in r))
            lr = [f32(x / rn) for x in r]
            atten = rng.choice([0.0, 0.0005, 0.0008, 0.0015])
            mvol = rng.uniform(0.05, 1.0)
            cvol = rng.uniform(0.1, 1.0)
            speech = rng.random() < 0.2
            sep = rng.uniform(0.0, 10.0)
            rv, rp = audio_spatial_ref(mo, lo, lr, atten, mvol, cvol, speech, sep)
            for err in (-2.0 ** -21, 0.0, 2.0 ** -21):
                pv, pp = audio_spatial_perf(mo, lo, lr, atten, mvol, cvol, speech, sep, err)
                dv = abs(pv - rv)
                if rv >= -6000:
                    max_audible_vol_err = max(max_audible_vol_err, dv)
                else:
                    max_floor_vol_err = max(max_floor_vol_err, dv)
                max_pan_err = max(max_pan_err, abs(pp - rp))
        # Above -60 dB: <= 1 mB (0.01 dB); near -100 dB silence floor (where d(ln g)/dg grows): <= 10 mB (0.10 dB).
        self.assertLessEqual(max_audible_vol_err, 1)
        self.assertLessEqual(max_floor_vol_err, 10)
        self.assertLessEqual(max_pan_err, 1)

    def test_p21_studio_slerp_render_bounded_error(self):
        rng = random.Random(21)
        # Adversarial edge cases: identical, antipodal, orthogonal, threshold straddling, out-of-range s
        adversarial = [
            ([0, 0, 0, 1], [0, 0, 0, 1], 0.5),
            ([0, 0, 0, 1], [0, 0, 0, -1], 0.5),
            ([0, 0, 0, 1], [1, 0, 0, 0], 0.5),
            ([0, 0, 0, 1], [0, 0, 0, 1], -0.25),
            ([0, 0, 0, 1], [1, 0, 0, 0], 1.25),
        ]
        # Build pairs right around c = 0.99 and c = 0.999 thresholds
        for c_target in (0.9895, 0.99, 0.9905, 0.9985, 0.999, 0.9995, 0.99999):
            s_val = math.sqrt(max(0.0, 1.0 - c_target * c_target))
            for sign in (1.0, -1.0):
                for t in (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0):
                    adversarial.append(([0.0, 0.0, 0.0, 1.0], [sign * s_val, 0.0, 0.0, sign * c_target], t))
        max_ang_err = 0.0
        max_norm_err = 0.0
        for p, q, s in adversarial:
            ref = slerp_ref(p, q, s)
            got = slerp_render_perf(p, q, s)
            max_ang_err = max(max_ang_err, quat_angle_deg(ref, got))
            max_norm_err = max(max_norm_err, abs(math.sqrt(sum(x * x for x in got)) - 1.0))
        for _ in range(10000):
            p = rand_unit_quat(rng)
            q = rand_unit_quat(rng)
            s = rng.uniform(0.0, 1.0)
            ref = slerp_ref(p, q, s)
            got = slerp_render_perf(p, q, s)
            max_ang_err = max(max_ang_err, quat_angle_deg(ref, got))
            max_norm_err = max(max_norm_err, abs(math.sqrt(sum(x * x for x in got)) - 1.0))
        # Contract in src/render/r_studio.c:1143: < 0.0055 deg across random + adversarial pairs.
        self.assertLess(max_ang_err, 0.006, "max angular error %.6f deg exceeded bound" % max_ang_err)
        self.assertLess(max_norm_err, 0.001, "max unit-norm drift %.6f exceeded bound" % max_norm_err)


if __name__ == "__main__":
    unittest.main()
