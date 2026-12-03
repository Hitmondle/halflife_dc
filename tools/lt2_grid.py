"""Build a compact 'LT2a' lightmap file (maps/<name>.lt2) from a PC v30 BSP.

The DC engine (Mod_TryLoadLt2Lighting, lightmap_mode 3) loads maps/<name>.lt2 instead of the BSP
lighting lump. Each face stores, per light style, a byte (ncols-2)<<4 | (nrows-2) and an
ncols x nrows grid of raw RGB samples that DC_SumBlockLights stretches bilinearly over the face.
The retail disc's maps use this; mod maps did not, so they kept full lightmaps
(16-bit after R_NewMap, 24-bit during the load).

File: b'LT2a', int data bytes, int face count, data padded to 4, int offset per face (-1 = unlit).
Grid choice: the smallest grid of point samples whose bilinear stretch stays within TOL of every
original sample (retail c1a0 grids: median max error 4, 90% under 9).

usage: lt2_grid.py <in.bsp> <out.lt2>   |   lt2_grid.py --selftest
"""
import math
import struct
import sys

TOL = 8


def _axis(n, size):
    """Per output texel (index into grid, weight of the next grid point), as the DC decoder walks it."""
    out = []
    for i in range(size):
        p = 0.0 if size == 1 else i * (n - 1) / (size - 1)
        k = min(int(p), n - 2)
        out.append((k, p - k))
    return out


def _fits(samples, smax, tmax, nc, nr, tol):
    cols = [round(j * (smax - 1) / (nc - 1)) for j in range(nc)]
    rows = [round(j * (tmax - 1) / (nr - 1)) for j in range(nr)]
    grid = [samples[r * smax + c] for r in rows for c in cols]
    sa, ta = _axis(nc, smax), _axis(nr, tmax)
    for t, (ti, tw) in enumerate(ta):
        for s, (si, sw) in enumerate(sa):
            a, b = grid[ti * nc + si], grid[ti * nc + si + 1]
            c, d = grid[(ti + 1) * nc + si], grid[(ti + 1) * nc + si + 1]
            o = samples[t * smax + s]
            for k in range(3):
                v = (a[k] * (1 - sw) + b[k] * sw) * (1 - tw) + (c[k] * (1 - sw) + d[k] * sw) * tw
                if abs(v - o[k]) > tol:
                    return None
    return grid


def encode_face(samples, smax, tmax, tol=TOL):
    """samples: smax*tmax RGB tuples of one style -> header byte + grid bytes."""
    cands = sorted((nc * nr, nc, nr) for nc in range(2, min(max(smax, 2), 17) + 1)
                   for nr in range(2, min(max(tmax, 2), 17) + 1))
    for _, nc, nr in cands:
        grid = _fits(samples, smax, tmax, nc, nr, tol)
        if grid is not None:
            break
    else:  # only a face over 17 samples wide can miss; keep the biggest grid
        _, nc, nr = cands[-1]
        grid = _fits(samples, smax, tmax, nc, nr, 256)
    return bytes([(nc - 2) << 4 | (nr - 2)]) + bytes(v for p in grid for v in p)


def _extents(bsp, lumps, face):
    _, _, firstedge, numedges, texinfo = struct.unpack_from("<hhihh", bsp, face)
    vecs = struct.unpack_from("<8f", bsp, lumps[6][0] + 40 * texinfo)
    mins, maxs = [1e30, 1e30], [-1e30, -1e30]
    for k in range(numedges):
        e = struct.unpack_from("<i", bsp, lumps[13][0] + 4 * (firstedge + k))[0]
        v = struct.unpack_from("<HH", bsp, lumps[12][0] + 4 * abs(e))[1 if e < 0 else 0]
        p = struct.unpack_from("<3f", bsp, lumps[3][0] + 12 * v)
        for j in range(2):
            # same float math as CalcSurfaceExtents
            val = p[0] * vecs[4 * j] + p[1] * vecs[4 * j + 1] + p[2] * vecs[4 * j + 2] + vecs[4 * j + 3]
            mins[j], maxs[j] = min(mins[j], val), max(maxs[j], val)
    return [(math.ceil(maxs[j] / 16) - math.floor(mins[j] / 16)) + 1 for j in range(2)]


def build(bsp):
    """PC v30 BSP bytes -> LT2a bytes, or None if the map has no lighting."""
    if struct.unpack_from("<i", bsp)[0] != 30:
        return None
    lumps = [struct.unpack_from("<ii", bsp, 4 + 8 * i) for i in range(15)]
    light_ofs, light_len = lumps[8]
    if not light_len:
        return None
    data, offsets = bytearray(), []
    for i in range(lumps[7][1] // 20):
        face = lumps[7][0] + 20 * i
        styles = bsp[face + 12:face + 16]
        lofs = struct.unpack_from("<i", bsp, face + 16)[0]
        if lofs == -1 or styles[0] == 255:
            offsets.append(-1)
            continue
        smax, tmax = _extents(bsp, lumps, face)
        offsets.append(len(data))
        base = light_ofs + lofs
        for st in styles:
            if st == 255:
                break
            n = smax * tmax
            if base + 3 * n > light_ofs + light_len:  # truncated lump: leave the face unlit, as the engine would read past it
                offsets[-1] = -1
                break
            data += encode_face([tuple(bsp[base + 3 * k:base + 3 * k + 3]) for k in range(n)], smax, tmax)
            base += 3 * n
    size = len(data)
    data += bytes(-size % 4)
    return b"LT2a" + struct.pack("<ii", size, len(offsets)) + bytes(data) + struct.pack("<%di" % len(offsets), *offsets)


def decode_face(blob, smax, tmax):
    """Mirror of DC_SumBlockLights mode 3 for one style (raw values, no gamma)."""
    nc, nr = (blob[0] >> 4) + 2, (blob[0] & 15) + 2
    g = [tuple(blob[1 + 3 * k:4 + 3 * k]) for k in range(nc * nr)]
    out = []
    for ti, tw in _axis(nr, tmax):
        for si, sw in _axis(nc, smax):
            a, b, c, d = g[ti * nc + si], g[ti * nc + si + 1], g[(ti + 1) * nc + si], g[(ti + 1) * nc + si + 1]
            out.append(tuple((a[k] * (1 - sw) + b[k] * sw) * (1 - tw) + (c[k] * (1 - sw) + d[k] * sw) * tw for k in range(3)))
    return out


def selftest():
    import random
    rnd = random.Random(1)
    for smax, tmax in [(1, 1), (2, 2), (5, 3), (17, 17), (9, 1)]:
        flat = [(100, 50, 25)] * (smax * tmax)
        blob = encode_face(flat, smax, tmax)
        assert blob[0] == 0 and len(blob) == 1 + 12, (smax, tmax)  # flat face -> 2x2 grid
        ramp = [(s * 10, t * 10, 7) for t in range(tmax) for s in range(smax)]
        assert len(encode_face(ramp, smax, tmax)) == 13  # linear ramp is exact on 2x2
        noise = [tuple(rnd.randrange(256) for _ in range(3)) for _ in range(smax * tmax)]
        dec = decode_face(encode_face(noise, smax, tmax), smax, tmax)
        assert max(abs(x - y) for p, q in zip(dec, noise) for x, y in zip(p, q)) <= TOL
    print("lt2_grid selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        with open(sys.argv[1], "rb") as f:
            out = build(f.read())
        if out:
            with open(sys.argv[2], "wb") as f:
                f.write(out)
            print(len(out), "bytes")
