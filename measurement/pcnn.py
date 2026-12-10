# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""PCNN container reader and model-stream parser for the 384x256 detectors.

Grammar derived from the public resource744 command list (WonderLantern
e7-bird-network commands.json) and checked against it event for event.
"""
import struct

def container(blob):
    assert blob[:4] == b'PCNN'
    w = struct.unpack_from('<20I', blob, 0)
    off, = struct.unpack_from('<Q', blob, 0x18)
    size, = struct.unpack_from('<Q', blob, 0x20)
    nout = w[0x44 // 4]
    outs = []
    for i in range(nout):
        outs.append(struct.unpack_from('<8I', blob, 0x70 + 32 * i))
    return dict(header=blob[:off], body=blob[off:off + size], outputs=outs,
                scratch=w[5])

def wrapped(blob):
    """Z8M1 wrapper used by the third-party files: 64-byte header + body."""
    assert blob[:4] == b'Z8M1'
    n, = struct.unpack_from('<I', blob, 0x10)
    assert len(blob) == 64 + n
    return blob[64:]

SIZES = {0x40: 1, 0x70: 1, 0x00: 1, 0x4c: 2, 0x20: 6, 0x22: 6, 0x30: 6,
         0x31: 6, 0x32: 6, 0x33: 6, 0x68: 3, 0x69: 3}

def parse(body):
    """Return (events, activations) in the form the reference core uses."""
    events, acts = [], {}
    p, batch = 0, 0
    cur = [[0, 0, 0]] * 16
    n = len(body)
    while p < n:
        w0, = struct.unpack_from('<H', body, p)
        major = w0 >> 8
        if major & 0xf8 == 0xa0:            # matrix block
            flags = w0
            addr, = struct.unpack_from('<I', body, p + 2)
            data = p + 6
            bias = data + 512 if flags & 0x200 else None
            events.append((p, 'matrix', dict(
                block=dict(flags=hex(flags), address=hex(addr),
                           data_body_offset=hex(data),
                           bias_body_offset=hex(bias) if bias else None),
                batch=batch)))
            p = data + 512 + (32 if bias else 0)
            if flags & 0x400:
                acts[batch] = cur
                batch += 1
            continue
        if major == 0x44:
            size = 1 if (w0 & 0xff) == 0x80 else 8
        elif major in SIZES:
            size = SIZES[major]
        else:
            raise ValueError('unknown op %#x at %#x' % (w0, p))
        words = list(struct.unpack_from('<%dH' % size, body, p))
        if major == 0x44:
            if size == 1:
                cur = [[0, 0, 0]] * 16
            else:
                kind = words[1] | words[2] << 16
                sign = words[3]
                shift = words[4] | words[5] << 16 | words[6] << 32 | words[7] << 48
                cur = [[kind >> 2 * i & 3, sign >> i & 1, shift >> 4 * i & 15]
                       for i in range(16)]
        events.append((p, 'control', dict(words=words)))
        p += 2 * size
        if major == 0 and w0 == 0:
            break
    return events, acts, p
