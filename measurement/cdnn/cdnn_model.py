# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Offline runner for the Nikon EXPEED7 "CDNN" (CEVA XM6 NeuPro-S, INT16) animal / vehicle detectors.

Reads a QDATA asset as bytes only (no code from the asset or its repository is executed).
See NOTES.md for the decoded layout and for what is established vs assumed.

    net = load_asset(path)                      # CdnnNet(path, leaky=0.125)
    outs = net.forward_float(x_u8)              # [N,C,16,24], [N,C,8,12] float32 logits (dequantized approximation)
    outs, stats = net.forward_int(x_u8)         # same through the fixed-point path, plus per-layer overflow counters
    x_u8, crop_box = preprocess(pil_image)      # centre crop 3:2, bilinear resize to 384x256, planes R,G,B

x_u8: uint8 array [N,3,256,384], planes R,G,B, full range 0..255 (real value = pixel / 256).
C = 30 (animal: 2 anchors x (5 + 10 classes)) or 26 (vehicle: 2 x (5 + 8)).
"""
import re
import struct

import numpy as np
import torch
import torch.nn.functional as F

MARK = b'\x5a\xa5\xa5\x5a'
TRAILER = b'\x01\x01\xff\xff\x7f\xff\xff\xff\x7f\x7f'
IN_W, IN_H = 384, 256
INPUT_REAL_PER_PIXEL = 1.0 / 256   # wrapper buffer descriptor carries float 1/256 next to 384, 256, 8 bit, 3 planes
LEAKY_SLOPE = 0.125            # INFERRED (three independent hints, no register spec): (1) stock negative limit is
#                                exactly -8*(hi+1) in every extra=-3 channel; (2) per-tile register word +0xf8 carries
#                                0x200 in every leaky layer (0.125 in Q4.12; runtime PReLU range is [-8,8)); (3) stock
#                                detection quality on COCO peaks at 0.12-0.13.  Darknet's default is 0.1: leaky=0.1.

class Layer:
    def __init__(self, **kw):
        self.__dict__.update(kw)

    def __repr__(self):
        d = {k: v for k, v in self.__dict__.items() if not isinstance(v, (np.ndarray, bytes))}
        return 'Layer(%s)' % d


def _unpack_weights(Wraw, cout_pad, cin, k, stride, lanes=16, variant=0):
    """Return int16 weights as [cout_pad, cin, k, k] from the accelerator storage order.

    1x1          : [oc/4][ic/4][oc%4][ic%4]
    stride-1 3x3 : [oc/o][ic/4][tap(ky*3+kx)][oc%o][ic%4]     o = lanes/4 (4 in 16-lane mode, 8 in 32-lane mode)
    stride-2 3x3 : [oc/8][ic][ty][tx][oc%8][py][px]   4x4 kernel index (2*ty+py, 2*tx+px), row/col 3 always
                   zero; 32 lanes = 8 oc x 4 phases
    variant=1 transposes ky/kx (used only to test the row/column convention).
    """
    if k == 1:
        W = Wraw.reshape(cout_pad // 4, cin // 4, 4, 4).transpose(0, 2, 1, 3).reshape(cout_pad, cin, 1, 1)
        return W
    if stride == 1:
        o = lanes // 4
        W = Wraw.reshape(cout_pad // o, cin // 4, 3, 3, o, 4).transpose(0, 4, 1, 5, 2, 3).reshape(cout_pad, cin, 3, 3)
    else:
        X = Wraw.reshape(cout_pad // 8, cin, 2, 2, 8, 2, 2)      # ocb, ic, ty, tx, o, py, px
        X = X.transpose(0, 4, 1, 2, 5, 3, 6)                     # ocb, o, ic, ty, py, tx, px
        K4 = X.reshape(cout_pad, cin, 4, 4)
        assert not K4[:, :, 3, :].any() and not K4[:, :, :, 3].any(), 'stride-2 kernel padding not zero'
        W = K4[:, :, :3, :3]
    if variant == 1:
        W = W.transpose(0, 1, 3, 2)
    return np.ascontiguousarray(W)


def _deinterleave(n):
    """Input slot t of a 16-lane 3x3 layer fed by a 32-lane layer reads producer channel 2*(t % (n/2)) + t // (n/2)."""
    return [2 * (t % (n // 2)) + t // (n // 2) for t in range(n)]


def parse_asset(path, variant=0):
    d = open(path, 'rb').read()
    assert d[4:13] == b'XM6NeuPro', 'not an XM6NeuPro asset'
    gsize, dsize = struct.unpack_from('<II', d, 0x40)
    assert 0x40 + gsize + dsize == len(d)
    g = d[:0x40 + gsize]
    start = g.find(b'\x05\x00\x00\x00data\x00\x01\x01')
    names = [(m.start(), m.group()) for m in
             re.finditer(rb'(layer\d+-(conv|maxpool|route|upsample)|data)\x00', g) if m.start() >= start]
    layers = []
    for i, (p, n) in enumerate(names):
        e = names[i + 1][0] if i + 1 < len(names) else len(g)
        body = g[p + len(n):e]
        name = n[:-1].decode()
        L = Layer(name=name, index=i, rec_off=p, kind=name.split('-')[-1] if name != 'data' else 'data')
        if L.kind == 'data':
            # float input scale and u8 geometry live in this record
            L.in_scale = float(struct.unpack_from('<f', body, 56)[0])      # real value of one int16 LSB
            L.in_w, L.in_h = struct.unpack_from('<II', body, 65)
            assert (L.in_w, L.in_h) == (IN_W, IN_H), (L.in_w, L.in_h)
            L.inputs = []
        else:
            L.level = struct.unpack_from('<I', body, 2)[0]
            nin = body[6]
            L.inputs = list(struct.unpack_from('<%dI' % nin, body, 7))
        if L.kind == 'conv':
            C = struct.unpack_from('<I', body, 34)[0]
            L.cout = C
            L.is_output = bool(body[31])
            q = 58
            if L.is_output:
                L.s_out_rec = np.frombuffer(body[q:q + 4 * C], '<f4').astype(np.float64)
                q = body.find(struct.pack('<I', C) + b'\x00', q + 4 * C)
            assert struct.unpack_from('<I', body, q)[0] == C
            L.act = body[q + 5]            # 2 = leaky relu (bn/scale/act folded), 0 = linear
            L.k = body[q + 7]
            assert body[q + 8] == L.k
            cw = struct.unpack_from('<20I', body, q + 9)
            L.stride = cw[2]
            assert cw[3] == L.stride
            L.pad = cw[5]
            L.pool = cw[13] if cw[11] else 0     # fused max pool (kernel = stride = cw[13])
            T = body.find(TRAILER)
            L.s_acc = np.frombuffer(body[T - 8 - 4 * C:T - 8], '<f4').astype(np.float64)
        elif L.kind == 'maxpool':
            L.pool = 2
        layers.append(L)

    # data section: one sub-table per accelerator segment
    convs = [L for L in layers if L.kind == 'conv']
    ci = 0
    for mp in [m.start() for m in re.finditer(MARK, d)]:
        B = mp - 0x3c
        nl = struct.unpack_from('<I', d, B + 8)[0]
        for li in range(nl):
            w = struct.unpack_from('<11I', d, B + 0x50 + 44 * li)
            L = convs[ci]
            ci += 1
            Cp = (w[5] - w[4]) // 2

            def seg(a, n, dt):
                return np.frombuffer(d, dtype=dt, count=n, offset=B + a)
            L.cout_pad = Cp
            L.file_off = dict(base=B, weights=B + w[0], bias=B + w[1], limits=B + w[2], shiftA=B + w[3],
                              mult=B + w[4], shiftB=B + w[5], extra=B + w[7], tile_cmds=B + w[8],
                              tile_table=B + w[10])
            L.n_tiles = w[9]
            tile0 = B + struct.unpack_from('<I', d, B + w[10] + 4)[0]       # first per-tile register block
            mode = d[tile0 + 0xae]                                           # 0x11: 16 lanes, 0x21: 32 lanes
            assert mode in (0x11, 0x21), hex(mode)
            L.lanes = 16 if mode == 0x11 else 32
            L.Wraw = seg(w[0], (w[1] - w[0]) // 2, '<i2')
            L.bias = seg(w[1], Cp, '<i4').astype(np.int64)
            lim = seg(w[2], 2 * Cp, '<i2').reshape(Cp, 2).astype(np.int64)
            L.lim_lo, L.lim_hi = lim[:, 0], lim[:, 1]
            L.shiftA = seg(w[3], Cp, 'u1').astype(np.int64)
            L.mult = seg(w[4], Cp, '<i2').astype(np.int64)
            L.shiftB = seg(w[5], Cp, 'u1').astype(np.int64)
            L.extra = seg(w[7], Cp, 'i1').astype(np.int64)
            assert w[6] == 0
    assert ci == len(convs)
    # shapes
    for L in layers:
        if L.kind == 'data':
            L.cout = 3
        elif L.kind == 'conv':
            L.cin = layers[L.inputs[0]].cout
            n = len(L.Wraw)
            if L.k == 1:
                L.cout_wpad = n // L.cin          # weights are padded to a multiple of 4, parameters to 16
                assert n == L.cout_wpad * L.cin and L.cout <= L.cout_wpad
            elif L.stride == 1:
                assert n == L.cout_pad * L.cin * 9
            else:
                assert n == L.cout_pad * L.cin * 16
            L.W = _unpack_weights(L.Wraw, L.cout_wpad if L.k == 1 else L.cout_pad, L.cin, L.k, L.stride, L.lanes,
                                  variant)
            # channel order between layers: a 16-lane 3x3 layer reading the output of a 32-lane layer (directly or
            # through that layer's fused pool) takes the channels de-interleaved; all other pairs are in order.
            src = layers[L.inputs[0]]
            L.in_perm = None
            if L.k == 3 and L.lanes == 16 and src.kind == 'conv' and src.lanes == 32:
                L.in_perm = _deinterleave(L.cin)
                Wn = np.empty_like(L.W)
                Wn[:, L.in_perm] = L.W          # column for producer channel p = slot t with in_perm[t] == p
                L.W = Wn
            # per-channel real value of one output LSB:  out_q = acc * mult / 2^(shiftA+shiftB+extra)
            C = L.cout
            L.s_out = L.s_acc * 2.0 ** (L.shiftA[:C] + L.shiftB[:C] + L.extra[:C]) / L.mult[:C]
        else:
            L.cout = layers[L.inputs[0]].cout
    return layers


class CdnnNet:
    def __init__(self, path, variant=0, leaky=LEAKY_SLOPE):
        self.path = path
        self.layers = parse_asset(path, variant)
        self.leaky = leaky
        self.outputs = [L.index for L in self.layers if L.kind == 'conv' and L.act == 0]
        self.in_scale = self.layers[0].in_scale
        # per-layer real scale of one LSB per channel
        self.scale = {0: np.full(3, self.in_scale)}
        for L in self.layers[1:]:
            if L.kind == 'conv':
                self.scale[L.index] = L.s_out
            else:
                self.scale[L.index] = self.scale[L.inputs[0]]
        # float weights
        for L in self.layers:
            if L.kind != 'conv':
                continue
            C = L.cout
            s_in = self.scale[L.inputs[0]]
            Wf = L.W[:C].astype(np.float64) * L.s_acc[:, None, None, None] / s_in[None, :, None, None]
            L.Wf = torch.from_numpy(Wf).float()
            L.bf = torch.from_numpy(L.bias[:C] * L.s_acc).float()
            L.Wi = torch.from_numpy(L.W[:C].astype(np.float64))

    # ---------------------------------------------------------------- float approximation
    @torch.no_grad()
    def forward_float(self, x_u8, return_all=False):
        x = torch.as_tensor(np.asarray(x_u8)).float() * INPUT_REAL_PER_PIXEL
        acts = {0: x}
        for L in self.layers[1:]:
            a = acts[L.inputs[0]]
            if L.kind == 'conv':
                y = F.conv2d(a, L.Wf, L.bf, stride=L.stride, padding=L.pad)
                if L.act == 2:
                    y = F.leaky_relu(y, self.leaky)
                if L.pool:
                    y = F.max_pool2d(y, L.pool, L.pool)
            elif L.kind == 'maxpool':
                y = F.max_pool2d(a, L.pool, L.pool)
            else:      # route
                y = a
            acts[L.index] = y
        if return_all:
            return acts
        return [acts[i].numpy() for i in self.outputs]

    # ---------------------------------------------------------------- fixed-point simulation
    @torch.no_grad()
    def forward_int(self, x_u8, mode='saturate', return_all=False):
        """Integer path. mode: 'saturate' (clamp at the stored limits / int16) or 'wrap' (int16 wrap after the
        output multiply, limits ignored). Returns (outputs as float via the stored output scales, stats).

        stats[layer name] = dict(n=values, acc32=accumulators outside int32, pre16=values outside int16 after the
        first shift, lim / lim_pos / lim_neg=values outside the stored (lo,hi) limit pair, out16=values outside
        int16 after activation and multiply if the limit pair were not applied, negprod16=negative values whose
        product t*mult>>(shiftB+extra) is below -32768 before any slope (only matters if the hardware multiplies
        before the leaky slope), max_abs_acc_bits, per_channel_lim)
        """
        x = torch.round(torch.as_tensor(np.asarray(x_u8)).double() * (INPUT_REAL_PER_PIXEL / self.in_scale))
        acts = {0: x}
        stats = {}
        for L in self.layers[1:]:
            a = acts[L.inputs[0]]
            if L.kind == 'conv':
                C = L.cout
                v = lambda arr: torch.from_numpy(arr[:C].astype(np.float64)).view(1, C, 1, 1)
                acc = F.conv2d(a, L.Wi, torch.from_numpy(L.bias[:C].astype(np.float64)),
                               stride=L.stride, padding=L.pad)            # exact: |acc| < 2^53
                st = dict(n=acc.numel())
                st['acc32'] = int(((acc > 2**31 - 1) | (acc < -2**31)).sum())
                t = torch.floor(acc / 2.0 ** v(L.shiftA))                  # arithmetic shift right
                st['pre16'] = int(((t > 32767) | (t < -32768)).sum())
                lo, hi = v(L.lim_lo), v(L.lim_hi)
                over = (t > hi) | (t < lo)
                st['lim'] = int(over.sum())
                st['lim_pos'] = int((t > hi).sum())
                st['lim_neg'] = int((t < lo).sum())
                # alternative order of operations (multiply before the leaky slope): negative products outside int16
                st['negprod16'] = int((torch.floor(t * v(L.mult) / 2.0 ** (v(L.shiftB) + v(L.extra))) < -32768).sum())
                st['max_abs_acc_bits'] = float(torch.log2(acc.abs().max() + 1))
                sh = 2.0 ** (v(L.shiftB) + v(L.extra))
                if L.act == 2:
                    lk = lambda z: torch.where(z < 0, torch.floor(z * self.leaky), z)
                else:
                    lk = lambda z: z
                y_free = torch.floor(lk(t) * v(L.mult) / sh)
                st['out16'] = int(((y_free > 32767) | (y_free < -32768)).sum())
                if mode == 'saturate':
                    tc = torch.minimum(torch.maximum(t, lo), hi)
                    y = torch.floor(lk(tc) * v(L.mult) / sh).clamp(-32768, 32767)
                else:
                    y = torch.remainder(y_free + 32768, 65536) - 32768
                st['per_channel_lim'] = over.sum(dim=(0, 2, 3)).numpy()
                stats[L.name] = st
                if L.pool:
                    y = F.max_pool2d(y, L.pool, L.pool)
            elif L.kind == 'maxpool':
                y = F.max_pool2d(a, L.pool, L.pool)
            else:
                y = a
            acts[L.index] = y
        if return_all:
            return acts, stats
        outs = []
        for i in self.outputs:
            s = torch.from_numpy(self.scale[i]).view(1, -1, 1, 1)
            outs.append((acts[i] * s).float().numpy())
        return outs, stats


def load_asset(path, **kw):
    return CdnnNet(path, **kw)


def preprocess(img, order='RGB'):
    """PIL image -> uint8 [3,256,384]: centre crop to 3:2, bilinear resize to 384x256."""
    from PIL import Image
    img = img.convert('RGB')
    w, h = img.size
    if w * 2 > h * 3:
        nw = int(round(h * 1.5)); x0 = (w - nw) // 2; box = (x0, 0, x0 + nw, h)
    else:
        nh = int(round(w / 1.5)); y0 = (h - nh) // 2; box = (0, y0, w, y0 + nh)
    im = img.crop(box).resize((IN_W, IN_H), Image.BILINEAR)
    a = np.asarray(im)
    if order == 'BGR':
        a = a[:, :, ::-1]
    elif order == 'YUV':
        a = np.asarray(im.convert('YCbCr'))
    return np.ascontiguousarray(a.transpose(2, 0, 1)), box


if __name__ == '__main__':
    import sys
    net = load_asset(sys.argv[1])
    for L in net.layers:
        if L.kind == 'conv':
            print('%-16s in=%s cin=%3d cout=%3d(pad %3d) k=%d s=%d pad=%d act=%d pool=%d tiles=%d out=%d  '
                  'shiftA %s mult %d..%d extra %s' % (
                      L.name, L.inputs, L.cin, L.cout, L.cout_pad, L.k, L.stride, L.pad, L.act, L.pool, L.n_tiles,
                      L.is_output, sorted(set(L.shiftA[:L.cout].tolist())), L.mult[:L.cout].min(),
                      L.mult[:L.cout].max(), sorted(set(L.extra[:L.cout].tolist()))))
            if L.is_output:
                print('    stored out scale vs derived: max rel err %.2e' % np.abs(L.s_out / L.s_out_rec - 1).max())
        else:
            print('%-16s in=%s' % (L.name, L.inputs))
