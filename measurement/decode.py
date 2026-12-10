# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Head decoder for the 384x256 PCNN detectors (744, 740, 750, 754).

Logic follows the decoded 744 consumer published with the public resource744
reproduction (wide_reference.c: objectness gate, per-class score gate, rank
curves, anchors, pre-sort pairwise suppression, 32 candidates, 16 outputs).
Per-job tables are read from the accelerator program image embedded in the
user's own Z6III C2.01 MAIN (offsets below are within that image).

Assumption (not traced in the accelerator program): jobs 740/750/754 use the
same consumer logic as 744 with their own tables. The 744-specific cross-class
suppression pair (0,4) is applied to 744 only.
"""
import struct
import numpy as np

IPU_BASE_C201 = 0x1FD8BFC      # MAIN.raw offset of the accelerator image (Z6III C2.01)

# job -> (token table offset, curve count, gate struct offset, class count,
#         anchors per stage, anchor table offset)
TABLES = {
    '744': dict(tokens=0x4ee48, n=24, gate=0x66578, ncls=6, fields=11, nanch=5, special=((0, 4),)),
    '740': dict(tokens=0x665b8, n=12, gate=0x72150, ncls=10, fields=15, nanch=4, special=()),
    '750': dict(tokens=0x171d4, n=32, gate=0x36614, ncls=8, fields=13, nanch=4, special=()),
    '754': dict(tokens=0x3e3ac, n=12, gate=0x49f44, ncls=3, fields=13, nanch=4, special=()),
    # 700: four single-anchor heads; token = (head index << 4) | anchor index (read from the
    # token table and confirmed on images: head 0 body/large anchor, 1 body, 2 face, 3 head)
    '700': dict(tokens=0x49f76, n=5, gate=0x4eda0, ncls=3, fields=8, nanch=2, special=(),
                heads=((0x01, 1), (0x10, 0), (0x20, 0), (0x30, 0)), anchor_idx=b'\x01\x00\x00\x00'),
}


class Tables:
    def __init__(self, main_path, job):
        t = TABLES[job]
        with open(main_path, 'rb') as f:
            f.seek(IPU_BASE_C201)
            ipu = f.read(0x80000)
        self.job = job
        self.ncls = t['ncls']
        self.fields = t['fields']
        self.special = t['special']
        n = t['n']
        self.tokens = list(struct.unpack_from('<%dH' % n, ipu, t['tokens']))
        cur = t['tokens'] + 2 * n
        self.curves = np.frombuffer(ipu, '<f4', 1000 * n, cur).reshape(n, 1000).copy()
        assert cur + 4000 * n == t['gate'], (hex(cur + 4000 * n), hex(t['gate']))
        assert (np.diff(self.curves, axis=1) >= 0).all()
        g = t['gate']
        self.objgate, self.scoregate, self.factor = struct.unpack_from('<3f', ipu, g)
        self.init = list(struct.unpack_from('<%dH' % self.ncls, ipu, g + 12))
        self.thr = list(struct.unpack_from('<%dH' % self.ncls, ipu, g + 12 + 2 * self.ncls))
        o = g + 12 + 4 * self.ncls
        na = t['nanch']
        if 'anchor_idx' in t:
            assert ipu[o:o + 4] == t['anchor_idx']
            o += 4
        else:
            idx = ipu[o:o + na]
            assert list(idx) == list(range(na)), idx.hex()
            o += na + (na & 1)
        self.heads = t.get('heads')
        self.anchors = [struct.unpack_from('<2H', ipu, o + 4 * a) for a in range(na)]
        # channels per anchor = 5 + (number of class channels in the head)
        self.initial = []
        for k in range(n):
            cls = min(self.tokens[k] >> 8 & 15, self.ncls - 1)
            self.initial.append(self.rank(k, self.scoregate, self.init[cls] - 1))

    def rank(self, k, v, low):
        """Binary search as in the reference consumer."""
        high = 999
        if low > high:
            return 1000
        c = self.curves[k]
        while low <= high:
            m = (low + high) // 2
            item = c[m]
            if v > item:
                low = m + 1
            elif item > v:
                high = m - 1
            else:
                return m
        return min(high + 1, 1000)

    def describe(self):
        return dict(job=self.job, objgate=self.objgate, scoregate=self.scoregate, factor=self.factor,
                    init=self.init, thr=self.thr, anchors=self.anchors,
                    tokens=['%d@%#x' % (t >> 8, t & 255) for t in self.tokens])


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def decode(*heads_in, T=None):
    """heads_in: the head arrays for one image, [C,H,W] each, in container order
    (fine [C,16,24] then coarse [C,8,12] for 744/740/750/754; four heads for 700).
    fields = channels per anchor in the head (5 + class channels).
    Returns (camera, raw):
      camera: list of [cx,cy,w,h,rank,cls] in 384x256 pixels, as the consumer emits (<=16)
      raw   : list of [cx,cy,w,h,prob,cls] for every (cell, anchor, class) above the gates
    """
    fields = T.fields
    cands = []   # in consumer visiting order
    raw = []
    plan = []
    if T.heads:
        for hi, (token, a) in enumerate(T.heads):
            plan.append((hi, 0, heads_in[hi], token, a))
    else:
        for st, head in enumerate(heads_in):
            for an in range(head.shape[0] // fields):
                plan.append((st, an, head[an * fields:(an + 1) * fields], (st << 4) + (2 if st else 0) + an, (2 if st else 0) + an))
    for st, an, blk, token, a in plan:
        H, W = blk.shape[1:]
        if True:
            blk = blk.astype(np.float64)
            obj = sigmoid(np.clip(blk[4], -40, 40))
            ks = [(c, T.tokens.index((c << 8) + token)) for c in range(fields - 5)
                  if ((c << 8) + token) in T.tokens]
            if not ks:
                continue
            rows, cols = np.nonzero(obj >= T.objgate)
            if a >= len(T.anchors):
                continue
            aw, ah = T.anchors[a]
            for r, c_ in zip(rows, cols):
                o = obj[r, c_]
                best, bcls = 0, 0
                x = (sigmoid(blk[0, r, c_]) + c_) / W * 384
                y = (sigmoid(blk[1, r, c_]) + r) / H * 256
                w = aw * np.exp(min(blk[2, r, c_], 20))
                h = ah * np.exp(min(blk[3, r, c_], 20))
                for c, k in ks:
                    comb = sigmoid(blk[5 + c, r, c_]) * o
                    if comb < T.scoregate:
                        continue
                    raw.append([x, y, w, h, comb, c])
                    rk = T.rank(k, np.float32(comb), T.initial[k] - 1)
                    if rk > best:
                        best, bcls = rk, c
                if best:
                    cands.append([x, y, w, h, best, bcls, (st, an, r, c_)])
    cands.sort(key=lambda z: z[6])
    cands = cands[:32]
    f = T.factor
    sc = [z[4] for z in cands]
    for i in range(len(cands)):
        if not sc[i]:
            continue
        a = cands[i]
        for j in range(i + 1, len(cands)):
            if not sc[j]:
                continue
            b = cands[j]
            pair = (a[5], b[5]) in T.special or (b[5], a[5]) in T.special
            if a[5] != b[5] and not pair:
                continue
            if not (f * (a[2] + b[2]) / 2 > abs(a[0] - b[0]) and f * (a[3] + b[3]) / 2 > abs(a[1] - b[1])):
                continue
            if (pair and a[5] == T.special[0][0]) or (a[5] == b[5] and sc[j] > sc[i]):
                sc[i] = 0
                break
            sc[j] = 0
    out = [[z[0], z[1], z[2], z[3], s, z[5]] for z, s in zip(cands, sc) if s]
    out.sort(key=lambda z: -z[4])
    return out[:16], raw
