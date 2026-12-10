# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Trainable version of the PCNN runner: same command order as runner.Net, with
weights and biases as torch parameters, so a model body can be fine-tuned and
written back in place (structure and every command byte unchanged).
"""
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
import pcnn


class TNet(nn.Module):
    def __init__(self, body, outputs):
        super().__init__()
        self.body = body
        self.outputs = outputs
        self.events, self.acts, _ = pcnn.parse(body)
        ws, bs = [], []
        self.mats = []          # per matrix event: (flags, address, weight index, bias index or -1, batch, data offset, bias offset)
        for p, kind, v in self.events:
            if kind != 'matrix':
                continue
            b = v['block']
            off = int(b['data_body_offset'], 16)
            ws.append(np.frombuffer(body, '<f2', 256, off).astype(np.float32).reshape(16, 16))
            bo = int(b['bias_body_offset'], 16) if b['bias_body_offset'] else None
            if bo is not None:
                bs.append(np.frombuffer(body, '<f2', 16, bo).astype(np.float32))
            v['mi'] = len(ws) - 1
            v['bi'] = len(bs) - 1 if bo is not None else -1
            v['flags'] = int(b['flags'], 16)
            v['address'] = int(b['address'], 16)
            v['woff'] = off
            v['boff'] = bo
        self.W = nn.Parameter(torch.from_numpy(np.stack(ws)))
        self.B = nn.Parameter(torch.from_numpy(np.stack(bs)))
        self.leak = {}
        for k, lanes in self.acts.items():
            s = torch.ones(16)
            for i, (kind, sign, shift) in enumerate(lanes):
                if kind == 2:
                    s[i] = (-1. if sign else 1.) * 2. ** -shift
            self.leak[k] = s[None, :, None, None]
        self.canvas = None

    @staticmethod
    def shape(hw, edge):
        h, w, stride = hw
        return ((h + bool(edge & 1) + bool(edge & 4) + stride - 1) // stride,
                (w + bool(edge & 16) + bool(edge & 64) + stride - 1) // stride)

    def forward(self, pixels):
        n = len(pixels)
        dev = pixels.device
        CH, CW = self.canvas or (256, 256)
        banks = [torch.zeros(n, 16, CH, CW, device=dev), torch.zeros(n, 16, CH, CW, device=dev)]
        work = torch.zeros(n, 0x60000 // 2 + 4096, device=dev)
        head = torch.zeros(n, 0x10000 // 2, device=dev)
        inp = pixels.reshape(n, -1)
        edge = 0
        hw = None
        acc = None
        mh = mw = 0
        for p, kind, v in self.events:
            if kind == 'matrix':
                flags = v['flags']
                address = v['address']
                srcbank = flags >> 8 & 1
                dstbank = 1 - srcbank
                h, w = self.shape(hw, edge)
                stride = hw[2]
                sx = (address >> 8 & 255) - bool(edge & 16)
                sy = (address & 255) - bool(edge & 1)
                ys = sy + torch.arange(h, device=dev) * stride
                xs = sx + torch.arange(w, device=dev) * stride
                ry = torch.arange(h, device=dev) * stride - int(bool(edge & 1))
                rx = torch.arange(w, device=dev) * stride - int(bool(edge & 16))
                vy = (ys >= 0) & (ys < 256) & (ry >= 0) & (ry < hw[0])
                vx = (xs >= 0) & (xs < 256) & (rx >= 0) & (rx < hw[1])
                mh = max(mh, int(ys.max()) + 1)
                mw = max(mw, int(xs.max()) + 1)
                x = banks[srcbank][:, :, ys.clamp(0, CH - 1)[:, None], xs.clamp(0, CW - 1)[None, :]]
                x = x * (vy[None, None, :, None] * vx[None, None, None, :])
                part = torch.einsum('oc,nchw->nohw', self.W[v['mi']], x)
                acc = part + self.B[v['bi']][None, :, None, None] if flags & 512 else acc + part
                if flags & 1024:
                    acc = torch.where(acc < 0, acc * self.leak[v['batch']].to(dev), acc)
                    ox = address >> 24 & 255
                    oy = address >> 16 & 255
                    mh = max(mh, oy + h)
                    mw = max(mw, ox + w)
                    nb = banks[dstbank].clone() if banks[dstbank].requires_grad else banks[dstbank]
                    nb[:, :, oy:oy + h, ox:ox + w] = acc
                    banks[dstbank] = nb
                    acc = None
                continue
            words = v['words']
            op = words[0]
            major = op >> 8
            if major == 0x4c:
                hw = (op & 255, words[1] & 4095, 2 if words[1] & 4096 else 1)
            elif major == 0x70:
                edge = op & 255
            elif major in (0x20, 0x22, 0x30, 0x31, 0x32, 0x33):
                h, w, _ = hw
                addr = words[1] << 16 | words[2]
                pitch = words[3]
                sx, sy, mask = words[4] >> 8, words[4] & 255, words[5]
                lane = mask.bit_length() - 1
                mh = max(mh, sy + h)
                mw = max(mw, sx + w)
                ar = torch.arange(h, device=dev)[:, None]
                ac = torch.arange(w, device=dev)[None, :]
                if major == 0x20:
                    index = addr + ar * pitch + ac
                    nb = banks[0].clone() if banks[0].requires_grad else banks[0]
                    nb[:, lane, sy:sy + h, sx:sx + w] = inp[:, index]
                    banks[0] = nb
                else:
                    index = addr // 2 + ar * (pitch // 2) + ac
                    if major == 0x22:
                        nb = banks[0].clone() if banks[0].requires_grad else banks[0]
                        nb[:, lane, sy:sy + h, sx:sx + w] = work[:, index]
                        banks[0] = nb
                    else:
                        z = banks[major & 1][:, lane, sy:sy + h, sx:sx + w]
                        if major in (0x32, 0x33):
                            work = work.clone() if work.requires_grad else work
                            work[:, index] = z
                        else:
                            head = head.clone() if head.requires_grad else head
                            head[:, index] = z
            elif major in (0x68, 0x69):
                h, w, _ = hw
                sx, sy = words[1] >> 8, words[1] & 255
                ox, oy = words[2] >> 8, words[2] & 255
                z = F.max_pool2d(banks[major & 1][:, :, sy:sy + h, sx:sx + w], 2)
                d = 1 - (major & 1)
                nb = banks[d].clone() if banks[d].requires_grad else banks[d]
                nb[:, :, oy:oy + z.shape[-2], ox:ox + z.shape[-1]] = z
                banks[d] = nb
                mh = max(mh, oy + z.shape[-2], sy + h)
                mw = max(mw, ox + z.shape[-1], sx + w)
        self.used = (mh, mw)
        outs = []
        off = 0
        for (W_, H_, C, stride, plane, *_r) in self.outputs:
            sw = stride // 2
            outs.append(head[:, off // 2: off // 2 + C * H_ * sw].reshape(n, C, H_, sw)[:, :, :, :W_])
            off += C * plane
        return outs

    def fit_canvas(self):
        """Dry run to find how much of the 256x256 bank the model touches."""
        with torch.no_grad():
            self.canvas = None
            self.forward(torch.zeros(1, 3, 256, 384))
            self.canvas = (min(256, self.used[0] + 2), min(256, self.used[1] + 2))
        return self.canvas

    def to_body(self):
        """Write the current parameters back into a copy of the body (fp16)."""
        out = bytearray(self.body)
        W = self.W.detach().cpu().numpy()
        B = self.B.detach().cpu().numpy()
        for p, kind, v in self.events:
            if kind != 'matrix':
                continue
            out[v['woff']:v['woff'] + 512] = W[v['mi']].astype('<f2').tobytes()
            if v['boff'] is not None:
                out[v['boff']:v['boff'] + 32] = B[v['bi']].astype('<f2').tobytes()
        return bytes(out)
