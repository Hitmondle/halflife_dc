#!/usr/bin/env python3
"""PC sky face (.tga) -> Dreamcast sky face (.pvr), the format R_LoadSkys reads.

usage: python -I tools/sky_pvr.py <in.tga> <out.pvr>
       python -I tools/sky_pvr.py --check <prototype desertXX.pvr dir> <PC valve/gfx/env dir>
Format, read from the May 15 prototype's own skies: GBIX + PVRT, 512x512 RGB565, VQ (256-entry codebook of
2x2 blocks, twiddled indices), same orientation as the PC face, PC 256x256 face upscaled with smoothing.
Lossy, as the prototype's skies are: --check compares the error against the prototype's desert sky.
"""
import heapq, itertools, struct, sys

SIZE = 512


def read_tga(path):
    """Uncompressed or RLE true-colour TGA -> (w, h, [(r,g,b)] row-major, top row first)."""
    b = path if isinstance(path, bytes) else open(path, "rb").read()  # bytes: a face read out of a .pak
    idlen, cmtype, itype = b[0], b[1], b[2]
    w, h, bpp, desc = struct.unpack_from("<HHBB", b, 12)
    if cmtype or itype not in (2, 10) or bpp not in (24, 32):
        raise ValueError("%s: only true-colour 24/32-bit TGA is supported (type %d, %d bpp)" % (path, itype, bpp))
    step, n, p = bpp // 8, w * h, 18 + idlen
    if itype == 2:
        px = b[p:p + n * step]
    else:
        px = bytearray()
        while len(px) < n * step:
            c = b[p]; p += 1
            if c & 0x80:
                px += b[p:p + step] * ((c & 0x7f) + 1); p += step
            else:
                k = ((c & 0x7f) + 1) * step; px += b[p:p + k]; p += k
    if len(px) < n * step:
        raise ValueError("%s: truncated pixel data" % path)
    rows = [[(px[i + 2], px[i + 1], px[i]) for i in range((y * w) * step, (y * w + w) * step, step)] for y in range(h)]
    if desc & 0x10:
        rows = [row[::-1] for row in rows]  # stored right-to-left
    if not desc & 0x20:
        rows.reverse()  # stored bottom-up
    return w, h, rows


def resample(rows, w, h):
    """Bilinear to SIZE x SIZE (pixel centres aligned)."""
    out = []
    for y in range(SIZE):
        fy = min(max((y + 0.5) * h / SIZE - 0.5, 0), h - 1)
        y0 = int(fy); y1 = min(y0 + 1, h - 1); ty = fy - y0
        r0, r1, row = rows[y0], rows[y1], []
        for x in range(SIZE):
            fx = min(max((x + 0.5) * w / SIZE - 0.5, 0), w - 1)
            x0 = int(fx); x1 = min(x0 + 1, w - 1); tx = fx - x0
            row.append(tuple((r0[x0][c] * (1 - tx) + r0[x1][c] * tx) * (1 - ty) + (r1[x0][c] * (1 - tx) + r1[x1][c] * tx) * ty
                             for c in range(3)))
        out.append(row)
    return out


BLOCK = ((0, 0), (0, 1), (1, 0), (1, 1))  # texel order inside a VQ entry


def twiddle(x, y):
    r = 0
    for b in range(9):
        r |= ((y >> b) & 1) << (2 * b) | ((x >> b) & 1) << (2 * b + 1)
    return r


def rgb565(c):
    r, g, b = (min(255, max(0, int(v + 0.5))) for v in c)
    return (r >> 3) << 11 | (g >> 2) << 5 | b >> 3


def median_cut(vecs, k):
    """Split the cluster with the largest squared error along its widest dimension until k clusters."""
    serial = itertools.count()

    def entry(idx):
        n = len(idx)
        mean = [sum(vecs[i][d] for i in idx) / n for d in range(12)]
        var = [sum((vecs[i][d] - mean[d]) ** 2 for i in idx) for d in range(12)]
        # Never use id(idx): allocator addresses are not a reproducible tie-breaker.
        return (-sum(var), next(serial), idx, mean, var)
    heap = [entry(list(range(len(vecs))))]
    while len(heap) < k and heap[0][0] < 0:
        _, _, idx, _, var = heapq.heappop(heap)
        d = var.index(max(var))
        idx.sort(key=lambda i: vecs[i][d])
        half = len(idx) // 2
        heapq.heappush(heap, entry(idx[:half])); heapq.heappush(heap, entry(idx[half:]))
    return [(e[2], e[3]) for e in heap]


def encode(img):
    vecs = []
    for by in range(SIZE // 2):
        for bx in range(SIZE // 2):
            vecs.append([c for dx, dy in BLOCK for c in img[2 * by + dy][2 * bx + dx]])
    codebook, index = [], [0] * len(vecs)
    for code, (members, mean) in enumerate(median_cut(vecs, 256)):
        codebook.append([rgb565(mean[3 * t:3 * t + 3]) for t in range(4)])
        for i in members:
            index[i] = code
    codebook += [[0] * 4] * (256 - len(codebook))  # flat images give fewer clusters
    tw = bytearray(len(vecs))
    half = SIZE // 2
    for i, code in enumerate(index):
        tw[twiddle(i % half, i // half)] = code
    body = b"".join(struct.pack("<4H", *e) for e in codebook) + bytes(tw)
    return (b"GBIX" + struct.pack("<II", 8, 0) + b"    " +
            b"PVRT" + struct.pack("<IBBHHH", 8 + len(body), 0x01, 0x03, 0, SIZE, SIZE) + body)


def decode(pvr):
    """Inverse of encode (also reads the prototype's skies): [(r,g,b)] rows."""
    if pvr[:4] != b"GBIX" or pvr[16:20] != b"PVRT" or pvr[24:26] != b"\x01\x03":
        raise ValueError("not a GBIX RGB565 VQ PVR")
    cb = [struct.unpack_from("<4H", pvr, 32 + 8 * i) for i in range(256)]
    idx, half = pvr[32 + 2048:], SIZE // 2
    img = [[None] * SIZE for _ in range(SIZE)]
    for by in range(half):
        for bx in range(half):
            e = cb[idx[twiddle(bx, by)]]
            for t, (dx, dy) in enumerate(BLOCK):
                v = e[t]
                img[2 * by + dy][2 * bx + dx] = ((v >> 11) << 3, ((v >> 5) & 63) << 2, (v & 31) << 3)
    return img


def convert(src, dst):
    w, h, rows = read_tga(src)
    open(dst, "wb").write(encode(resample(rows, w, h)))


def error(img, rows, w):
    """Mean squared error per channel against the PC face, sampled at the PC resolution."""
    s, k = 0, SIZE // w
    for y in range(w):
        for x in range(w):
            p, q = img[y * k][x * k], rows[y][x]
            s += sum((p[c] - q[c]) ** 2 for c in range(3))
    return s / (w * w * 3)


def check(proto_dir, pc_dir):
    for suf in ("rt", "bk", "lf", "ft", "up", "dn"):
        w, h, rows = read_tga("%s/desert%s.tga" % (pc_dir, suf))
        ours = error(decode(encode(resample(rows, w, h))), rows, w)
        proto = error(decode(open("%s/desert%s.pvr" % (proto_dir, suf), "rb").read()), rows, w)
        print("desert%s: MSE ours %.1f, prototype %.1f" % (suf, ours, proto))
        assert ours <= proto * 1.5, "encoder quality well below the prototype's own skies"
    print("sky_pvr check: PASS")


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        check(sys.argv[2], sys.argv[3])
    else:
        convert(sys.argv[1], sys.argv[2])
