# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Locate the bias value behind each head output channel in a PCNN model stream
and apply offsets to chosen channels (a score recalibration that changes no
weights and no structure).
"""
import struct
import numpy as np
import pcnn


def head_bias_map(body, outputs):
    """Return {(output index, channel): body offset of its fp16 bias}."""
    events, acts, _ = pcnn.parse(body)
    last = {}          # (bank, x, y) -> bias offset of the batch that last wrote there
    cur_bias = None
    planes, off = [], 0
    for (W, H, C, stride, plane, *_r) in outputs:
        planes.append((off, C, plane))
        off += C * plane
    out = {}
    for p, kind, v in events:
        if kind == 'matrix':
            flags = int(v['block']['flags'], 16)
            if flags & 0x200:
                cur_bias = int(v['block']['bias_body_offset'], 16)
            if flags & 0x400:
                addr = int(v['block']['address'], 16)
                last[(1 - (flags >> 8 & 1), addr >> 24 & 255, addr >> 16 & 255)] = cur_bias
            continue
        w = v['words']
        major = w[0] >> 8
        if major in (0x30, 0x31):
            addr = w[1] << 16 | w[2]
            lane = w[5].bit_length() - 1
            for oi, (o, C, plane) in enumerate(planes):
                if o <= addr < o + C * plane:
                    out[(oi, (addr - o) // plane)] = last[(major & 1, w[4] >> 8, w[4] & 255)] + 2 * lane
    return out


def apply_offsets(body, outputs, offsets):
    """offsets: {(output index, channel): delta}. Returns new body bytes."""
    m = head_bias_map(body, outputs)
    b = bytearray(body)
    for key, delta in offsets.items():
        o = m[key]
        val = np.frombuffer(bytes(b[o:o + 2]), '<f2')[0]
        b[o:o + 2] = np.float16(float(val) + delta).tobytes()
    return bytes(b)
