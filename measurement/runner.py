# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Run a parsed PCNN detector stream on the CPU in ordinary float32.

The command order, addressing and activation rule follow the public resource744
reproduction (WonderLantern e7-bird-network); this file is an independent
float32 implementation and imports none of that code. The camera's accelerator
uses half precision with truncation; check_fast.py measures how far float32 is
from the published hardware-replay outputs.
"""
import numpy as np, torch, torch.nn.functional as F
import pcnn


class Net:
    def __init__(self, body, outputs):
        self.events, self.acts, _ = pcnn.parse(body)
        self.outputs = outputs
        for p, kind, v in self.events:
            if kind != 'matrix':
                continue
            b = v['block']
            v['flags'] = int(b['flags'], 16)
            v['address'] = int(b['address'], 16)
            v['weight'] = torch.from_numpy(np.frombuffer(body, '<f2', 256, int(b['data_body_offset'], 16)).astype(np.float32).reshape(16, 16))
            o = b['bias_body_offset']
            v['bias'] = torch.from_numpy(np.frombuffer(body, '<f2', 16, int(o, 16)).astype(np.float32)) if o else None
        self.leak = {}
        for k, lanes in self.acts.items():
            s = torch.ones(16)
            for i, (kind, sign, shift) in enumerate(lanes):
                assert kind in (0, 2), kind
                if kind == 2:
                    s[i] = (-1. if sign else 1.) * 2. ** -shift
            self.leak[k] = s[None, :, None, None]

    # arithmetic hooks (float32 here; exact.py overrides them)
    def dot(self, w, x):
        return torch.einsum('oc,nchw->nohw', w, x)

    def add(self, a, b):
        return a + b

    def activate(self, acc, batch):
        return torch.where(acc < 0, acc * self.leak[batch], acc)

    @staticmethod
    def shape(hw, edge):
        h, w, stride = hw
        return ((h + bool(edge & 1) + bool(edge & 4) + stride - 1) // stride,
                (w + bool(edge & 16) + bool(edge & 64) + stride - 1) // stride)

    @torch.inference_mode()
    def __call__(self, pixels):
        """pixels: float tensor [n,3,256,384] = u8/256. Returns heads [n,C,H,W]."""
        n = len(pixels)
        banks = torch.zeros(2, n, 16, 256, 256)
        work = torch.zeros(n, 1048576 // 2)
        head = torch.zeros(n, 0x20000 // 2)
        inp = pixels.reshape(n, -1)
        edge = 0
        hw = None
        acc = None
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
                ys = sy + torch.arange(h) * stride
                xs = sx + torch.arange(w) * stride
                ry = torch.arange(h) * stride - int(bool(edge & 1))
                rx = torch.arange(w) * stride - int(bool(edge & 16))
                vy = (ys >= 0) & (ys < 256) & (ry >= 0) & (ry < hw[0])
                vx = (xs >= 0) & (xs < 256) & (rx >= 0) & (rx < hw[1])
                x = banks[srcbank][:, :, ys.clamp(0, 255)[:, None], xs.clamp(0, 255)[None, :]]
                x = x * (vy[None, None, :, None] * vx[None, None, None, :])
                part = self.dot(v['weight'], x)
                acc = self.add(v['bias'][None, :, None, None], part) if flags & 512 else self.add(acc, part)
                if flags & 1024:
                    acc = self.activate(acc, v['batch'])
                    ox = address >> 24 & 255
                    oy = address >> 16 & 255
                    banks[dstbank, :, :, oy:oy + h, ox:ox + w] = acc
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
                assert mask and mask & mask - 1 == 0
                lane = mask.bit_length() - 1
                if major == 0x20:
                    index = addr + torch.arange(h)[:, None] * pitch + torch.arange(w)[None, :]
                    banks[0, :, lane, sy:sy + h, sx:sx + w] = inp[:, index]
                else:
                    index = addr // 2 + torch.arange(h)[:, None] * (pitch // 2) + torch.arange(w)[None, :]
                    if major == 0x22:
                        banks[0, :, lane, sy:sy + h, sx:sx + w] = work[:, index]
                    else:
                        z = banks[major & 1, :, lane, sy:sy + h, sx:sx + w]
                        if major in (0x32, 0x33):
                            work[:, index] = z
                        else:
                            head[:, index] = z
            elif major in (0x68, 0x69):
                h, w, _ = hw
                sx, sy = words[1] >> 8, words[1] & 255
                ox, oy = words[2] >> 8, words[2] & 255
                z = F.max_pool2d(banks[major & 1, :, :, sy:sy + h, sx:sx + w], 2)
                banks[1 - (major & 1), :, :, oy:oy + z.shape[-2], ox:ox + z.shape[-1]] = z
            elif major in (0x00, 0x40, 0x44):
                pass
            else:
                raise ValueError((hex(p), hex(op)))
        outs = []
        off = 0
        for (W, H, C, stride, plane, *_r) in self.outputs:
            sw = stride // 2
            outs.append(head[:, off // 2: off // 2 + C * H * sw].reshape(n, C, H, sw)[:, :, :, :W].clone())
            off += C * plane
        return outs


FILES = {'700': ('pcnnp_700_people.bin', 'PCNNP700.BIN'), '740': ('pcnnp_740_animal.bin', 'PCNNP740.BIN'),
         '744': ('pcnnp_744_bird.bin', 'PCNNP744_V3.BIN'), '750': ('pcnnp_750_vehicle.bin', 'PCNNP750.BIN'),
         '754': ('pcnnp_754_airplane.bin', 'PCNNP754.BIN')}


def load_pair(root, job, variant=None):
    """Return (stock container dict, replacement body bytes)."""
    s, o = FILES[job]
    if variant:
        o = variant
    c = pcnn.container(open(f'{root}/e7_weights/ipu/{s}', 'rb').read())
    ob = pcnn.wrapped(open(o if o.startswith('/') else f'{root}/optimized_models/ipu/{o}', 'rb').read())
    return c, ob
