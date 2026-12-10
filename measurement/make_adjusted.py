# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Write a copy of a third-party 744 model file with a presence-score offset.

Only the output biases of the "something is here" channels change (5 half-floats
for the bird model); weights and structure are untouched. The 64-byte wrapper's
two CRC-32 fields are recomputed.
Usage: make_adjusted.py <stock 744 container> <input Z8M1 file> <offset> <output file>
"""
import sys, struct, zlib
import pcnn, head_bias

stock, src, delta, dst = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
c = pcnn.container(open(stock, 'rb').read())
blob = open(src, 'rb').read()
hdr, body = bytearray(blob[:64]), blob[64:]
assert zlib.crc32(body) == struct.unpack_from('<I', hdr, 0x14)[0], 'payload CRC'
assert zlib.crc32(bytes(hdr[:0x3c])) == struct.unpack_from('<I', hdr, 0x3c)[0], 'wrapper CRC'
fields = 11
offs = {}
for oi, o in enumerate(c['outputs']):
    for an in range(o[2] // fields):
        offs[(oi, an * fields + 4)] = delta
nb = head_bias.apply_offsets(body, c['outputs'], offs)
struct.pack_into('<I', hdr, 0x14, zlib.crc32(nb))
struct.pack_into('<I', hdr, 0x3c, zlib.crc32(bytes(hdr[:0x3c])))
open(dst, 'wb').write(bytes(hdr) + nb)
print('wrote', dst, 'bytes changed in payload:', sum(a != b for a, b in zip(body, nb)))
