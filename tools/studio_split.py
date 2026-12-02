"""Split the animations of a single-group PC studio model (v10) into demand-loaded sequence groups.

OpFor's own models keep every animation inside the .mdl (scientist.mdl: 595 KB of 730 KB). The DC engine
loads a model's whole non-texture part (bytes 0..texturedataindex) as one cache block, so of1a1 failed
with "Out of cache memory" asking for 594,856 contiguous bytes. Valve's studiomdl solves this with
$sequencegroupsize: animations live in <name>01.mdl, <name>02.mdl ... and R_GetAnim loads each group
into the cache on demand (evictable). This does the same at build time. The model is unchanged:
selftest() decodes every structure the engine reads from both versions and compares them.
"""
import struct

IDST, IDSQ, VERSION = 0x54534449, 0x51534449, 10
HDR = 244
SEQ, GROUP, TEX, BODY, MODEL, MESH, ANIM = 176, 104, 80, 76, 112, 20, 12
MAX_GROUPS = 16                       # R_GetAnim / R_StudioCacheAnim calloc 16 cache slots
GROUP_BYTES = 48 * 1024               # contiguous cache each group needs; of1a1 had ~200 KB free pieces
MIN_ANIM_BYTES = 24 * 1024            # below this the head is small enough to load whole

H = dict(boneindex=144, bonecontrollerindex=152, hitboxindex=160, seqindex=168, seqgroupindex=176,
         textureindex=184, texturedataindex=188, skinindex=200, bodypartindex=208, attachmentindex=216,
         soundindex=224, soundgroupindex=232, transitionindex=240)


def i32(b, o):
    return struct.unpack_from("<i", b, o)[0]


def offset_fields(b):
    """(file position, value) of every absolute file offset outside the animation data."""
    out = [(H[k], i32(b, H[k])) for k in H if k != "seqgroupindex"]
    numseq, seqindex = i32(b, 164), i32(b, 168)
    for s in range(numseq):
        p = seqindex + s * SEQ
        out += [(p + 52, i32(b, p + 52)), (p + 64, i32(b, p + 64)), (p + 88, i32(b, p + 88)), (p + 92, i32(b, p + 92))]
    for t in range(i32(b, 180)):
        p = i32(b, 184) + t * TEX
        out.append((p + 76, i32(b, p + 76)))
    for bp in range(i32(b, 204)):
        p = i32(b, 208) + bp * BODY
        out.append((p + 72, i32(b, p + 72)))
        for m in range(i32(b, p + 64)):
            q = i32(b, p + 72) + m * MODEL
            out += [(q + o, i32(b, q + o)) for o in (76, 84, 88, 96, 100, 108)]
            for k in range(i32(b, q + 72)):
                r = i32(b, q + 76) + k * MESH
                out += [(r + 4, i32(b, r + 4)), (r + 16, i32(b, r + 16))]
    return out


def anim_end(b, base, numframes, numbones, numblends):
    """End of the bytes the anim structs at base (and their value streams) occupy."""
    end = base + numblends * numbones * ANIM
    for k in range(numblends * numbones):
        a = base + k * ANIM
        for ch in range(6):
            o = struct.unpack_from("<H", b, a + ch * 2)[0]
            if not o:
                continue
            p, f = a + o, 0
            while f < numframes:
                valid, total = b[p], b[p + 1]
                if total == 0:      # studiomdl wrapped a run of 256 frames to 0 (sequences over 510 frames): stream ends here
                    break
                f += total
                p += 2 * (valid + 1)
            end = max(end, p)
    return end


def split(data, path, avoid=()):
    """-> (new main .mdl bytes, [(group path, bytes)]) or None when the model does not need splitting.
    Only group 0 (animations inside the .mdl) moves; existing external groups keep their numbers and files."""
    b = bytes(data)
    if len(b) < HDR or i32(b, 0) != IDST or i32(b, 4) != VERSION or i32(b, 164) < 1:
        return None
    numbones, numseq, seqindex = i32(b, 140), i32(b, 164), i32(b, 168)
    ngroups, gtable = i32(b, 172), i32(b, 176)
    if not 1 <= ngroups < MAX_GROUPS or i32(b, gtable + 100) != 0:     # group 0 "data" hack must be unused
        return None
    seqs = []
    for s in range(numseq):
        p = seqindex + s * SEQ
        if i32(b, p + 156) == 0:
            seqs.append((i32(b, p + 124), s, i32(b, p + 56), i32(b, p + 120)))
    if not seqs:
        return None
    start = min(a for a, _, _, _ in seqs)
    others = [v for _, v in offset_fields(b) if v > start] + [v for v in (gtable,) if v > start]
    stop = min(others) if others else len(b)
    if stop - start < MIN_ANIM_BYTES or stop > i32(b, 188):
        return None
    # each sequence's block runs to the next block; check its streams stay inside it
    starts = sorted({a for a, _, _, _ in seqs}) + [stop]
    extent = {starts[i]: (starts[i], starts[i + 1]) for i in range(len(starts) - 1)}
    for a, s, nf, nb in seqs:
        if anim_end(b, a, nf, numbones, nb) > extent[a][1]:
            return None
    if any(start <= v < stop for _, v in offset_fields(b)) or start <= gtable < stop:
        return None
    # pack blocks into the free group numbers, growing the group size until they fit
    blocks, free = starts[:-1], MAX_GROUPS - ngroups
    size = max(GROUP_BYTES, -(-(stop - start) // free))
    while True:
        groups, cur, used = [], [], 0
        for a in blocks:
            n = extent[a][1] - extent[a][0]
            if cur and used + n > size:
                groups.append(cur)
                cur, used = [], 0
            cur.append(a)
            used += n
        groups.append(cur)
        if len(groups) <= free:
            break
        size = size * 5 // 4
    taken = {b[gtable + g * GROUP + 32:gtable + g * GROUP + 96].split(b"\0")[0].decode("latin-1").lower().replace("\\", "/")
             for g in range(ngroups)} | set(avoid)
    names, k = [], ngroups
    while len(names) < len(groups):                 # <name>NN.mdl, skipping numbers the mod already uses
        n = "%s%02d.mdl" % (path[:-4], k)
        if n not in taken:
            names.append(n)
        k += 1
        if k > 99:
            return None
    where, files = {}, []
    for g, blk in enumerate(groups):
        body, pos = bytearray(), 76
        for a in blk:
            where[a] = (ngroups + g, pos + len(body))
            body += b[extent[a][0]:extent[a][1]]
        hdr = struct.pack("<ii64si", IDSQ, VERSION, names[g].encode("latin-1"), 76 + len(body))
        files.append((names[g], hdr + bytes(body)))
    # main file: animation region replaced by the group table (existing entries, then the new ones)
    table = bytearray(b[gtable:gtable + ngroups * GROUP])
    for g, n in enumerate(names):
        table += struct.pack("<32s64sii", ("seq%02d" % (ngroups + g)).encode(), n.encode("latin-1"), 0, 0)
    shift = (stop - start) - len(table)
    if shift <= 0:
        return None
    out = bytearray(b[:start] + bytes(table) + b[stop:])
    for pos, v in offset_fields(b):
        if v >= stop:
            struct.pack_into("<i", out, pos if pos < start else pos - shift, v - shift)
    struct.pack_into("<i", out, 72, len(out))
    struct.pack_into("<ii", out, 172, ngroups + len(names), start)
    sq = seqindex if seqindex < start else seqindex - shift
    for a, s, _, _ in seqs:
        g, pos = where[a]
        struct.pack_into("<i", out, sq + s * SEQ + 124, pos)
        struct.pack_into("<i", out, sq + s * SEQ + 156, g)
    return bytes(out), files


def decode(main, groups):
    """Everything the engine reads from a model, independent of file layout (for selftest)."""
    b = main
    numbones = i32(b, 140)
    r = [b[8:72], b[76:140], struct.unpack_from("<i", b, 140), struct.unpack_from("<i", b, 148)]
    r.append(b[i32(b, 144):i32(b, 144) + numbones * 112])
    r.append(b[i32(b, 152):i32(b, 152) + i32(b, 148) * 24])
    r.append(b[i32(b, 160):i32(b, 160) + i32(b, 156) * 32])
    r.append(b[i32(b, 216):i32(b, 216) + i32(b, 212) * 88])
    r.append(b[i32(b, 200):i32(b, 200) + i32(b, 192) * i32(b, 196) * 2])
    gdata = {0: b}
    for g in range(1, i32(b, 172)):
        name = b[i32(b, 176) + g * GROUP + 32:i32(b, 176) + g * GROUP + 96].split(b"\0")[0].decode()
        gdata[g] = groups[name]
    for s in range(i32(b, 164)):
        p = i32(b, 168) + s * SEQ
        r.append(b[p:p + 52] + b[p + 56:p + 64] + b[p + 68:p + 88] + b[p + 96:p + 124] + b[p + 128:p + 156] + b[p + 160:p + 176])
        r.append(b[i32(b, p + 52):i32(b, p + 52) + i32(b, p + 48) * 76])
        r.append(b[i32(b, p + 64):i32(b, p + 64) + i32(b, p + 60) * 20 * i32(b, p + 56)])
        g = i32(b, p + 156)
        d, a = gdata[g], i32(b, p + 124) + (i32(b, i32(b, 176) + 100) if g == 0 else 0)
        nf, nb = i32(b, p + 56), i32(b, p + 120)
        for k in range(nb * numbones):
            for ch in range(6):
                o = struct.unpack_from("<H", d, a + k * ANIM + ch * 2)[0]
                if not o:
                    r.append(None)
                    continue
                q, f = a + k * ANIM + o, 0
                start = q
                while f < nf and d[q + 1]:
                    f += d[q + 1]
                    q += 2 * (d[q] + 1)
                r.append(d[start:q])
    for t in range(i32(b, 180)):
        p = i32(b, 184) + t * TEX
        w, h = i32(b, p + 68), i32(b, p + 72)
        r.append(b[p:p + 76])
        r.append(b[i32(b, p + 76):i32(b, p + 76) + w * h + 768])
    for bp in range(i32(b, 204)):
        p = i32(b, 208) + bp * BODY
        r.append(b[p:p + 72])
        for m in range(i32(b, p + 64)):
            q = i32(b, p + 72) + m * MODEL
            nv, nn = i32(b, q + 80), i32(b, q + 92)
            r += [b[q:q + 76] + b[q + 80:q + 84] + b[q + 92:q + 96] + b[q + 104:q + 108],
                  b[i32(b, q + 84):i32(b, q + 84) + nv], b[i32(b, q + 88):i32(b, q + 88) + nv * 12],
                  b[i32(b, q + 96):i32(b, q + 96) + nn], b[i32(b, q + 100):i32(b, q + 100) + nn * 12]]
            for k in range(i32(b, q + 72)):
                m0 = i32(b, q + 76) + k * MESH
                r.append(b[m0:m0 + 4] + b[m0 + 8:m0 + 16])
                t0 = t = i32(b, m0 + 4)
                while True:
                    n = abs(struct.unpack_from("<h", b, t)[0])
                    t += 2 + n * 8
                    if n == 0:
                        break
                r.append(b[t0:t])
    return r


def _synthetic():
    """Small v10 model: 2 bones, 3 sequences (one with 2 blends), a mesh, a texture."""
    numbones, frames = 2, 4
    body = bytearray(HDR)
    def at():
        return len(body)
    bone_ofs = at(); body += b"".join(struct.pack("<32sii6i6f6f", b"b%d" % i, i - 1, 0, *([-1] * 6), *([0.0] * 6), *([1.0] * 6)) for i in range(numbones))
    seq_ofs = at(); body += bytes(3 * SEQ)
    ev_ofs = at(); body += struct.pack("<iii64s", 1, 1004, 0, b"x")
    grp_ofs = at(); body += struct.pack("<32s64sii", b"default", b"", 0, 0)
    anims = []
    for s, blends in enumerate((1, 2, 1)):
        anims.append(at())
        n = blends * numbones
        structs, vals = bytearray(), bytearray()
        for k in range(n):
            offs = []
            for ch in range(6):
                if (k + ch + s) % 3 == 0:
                    offs.append(0)
                    continue
                offs.append(n * ANIM - k * ANIM + len(vals))
                vals += bytes([frames, frames]) + b"".join(struct.pack("<h", 100 * s + 10 * k + ch + f) for f in range(frames))
            structs += struct.pack("<6H", *offs)
        body += structs + vals + bytes(40000)          # padding: makes the region worth splitting
        if len(body) % 4:
            body += bytes(4 - len(body) % 4)
    tex_ofs = at(); body += struct.pack("<64siiii", b"t.bmp", 0, 4, 4, 0)
    skin_ofs = at(); body += struct.pack("<h", 0) + bytes(2)
    bp_ofs = at(); body += struct.pack("<64siii", b"body", 1, 1, 0)
    mdl_ofs = at(); body += bytes(MODEL)
    vi_ofs = at(); body += bytes([0, 1, 1, 0])
    v_ofs = at(); body += b"".join(struct.pack("<3f", i, 2 * i, 3 * i) for i in range(4))
    ni_ofs = at(); body += bytes([1, 0])
    n_ofs = at(); body += b"".join(struct.pack("<3f", 0, 0, 1) for _ in range(2))
    mesh_ofs = at(); body += struct.pack("<5i", 1, 0, 0, 2, 0)
    tri_ofs = at(); body += struct.pack("<h12h", 3, 0, 0, 0, 0, 1, 1, 1, 1, 2, 0, 2, 2) + struct.pack("<h", 0)
    if len(body) % 4:
        body += bytes(4 - len(body) % 4)
    texdata = at(); body += bytes(range(16)) + bytes(768)
    struct.pack_into("<i", body, tex_ofs + 76, texdata)
    struct.pack_into("<64siiiiiiiiiiii", body, mdl_ofs, b"m", 0, 1.0 and 0, 1, mesh_ofs, 4, vi_ofs, v_ofs, 2, ni_ofs, n_ofs, 0, 0)
    struct.pack_into("<i", body, mesh_ofs + 4, tri_ofs)
    struct.pack_into("<i", body, bp_ofs + 72, mdl_ofs)
    for s, blends in enumerate((1, 2, 1)):
        p = seq_ofs + s * SEQ
        struct.pack_into("<32sfiiiiiiii", body, p, b"seq%d" % s, 30.0, 0, 0, 0, 1 if s == 1 else 0, ev_ofs if s == 1 else 0, frames, 0, 0)
        struct.pack_into("<ii", body, p + 120, blends, anims[s])
    struct.pack_into("<ii64si", body, 0, IDST, VERSION, b"t.mdl", len(body))
    struct.pack_into("<iiiiiiiiiiiiiiiiiiiiiiiiii", body, 140, numbones, bone_ofs, 0, at(), 0, at(), 3, seq_ofs, 1, grp_ofs,
                     1, tex_ofs, texdata, 1, 1, skin_ofs, 1, bp_ofs, 0, at(), 0, 0, 0, 0, 0, 0)
    return bytes(body)


def selftest():
    global MIN_ANIM_BYTES, GROUP_BYTES
    saved = MIN_ANIM_BYTES, GROUP_BYTES
    MIN_ANIM_BYTES, GROUP_BYTES = 1024, 60000
    try:
        src = _synthetic()
        res = split(src, "models/t.mdl")
        assert res, "synthetic model was not split"
        main, groups = res
        assert len(groups) >= 2 and i32(main, 172) == len(groups) + 1
        assert decode(main, dict(groups)) == decode(src, {}), "split model differs"
        assert len(main) < len(src)
        assert split(main, "models/t.mdl") is None                # already grouped: left alone
    finally:
        MIN_ANIM_BYTES, GROUP_BYTES = saved
    return True


if __name__ == "__main__":
    print("studio_split selftest:", "OK" if selftest() else "FAILED")
