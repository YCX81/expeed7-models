# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Write a copy of a third-party accelerator model file with a presence-score offset per box size.

Usage: make_adjusted_anchor.py <stock container of the same job> <input Z8M1 file> <output file> a0 a1 ...
Bird model (744, 11 values per box): a0, a1 = the two box sizes of the fine output (eyes, heads); a2..a4 = the
three of the coarse output (bodies). Other jobs: set E7_FIELDS (740: 15, 750: 13) and give one offset per box
size, fine output first (two each for 740 and 750).
Only the output biases of the "something is here" channels change; the wrapper's two CRC-32 fields are recomputed.
"""
import os, sys, struct, zlib
import pcnn, head_bias

stock, src, dst = sys.argv[1:4]
A = [float(x) for x in sys.argv[4:]]
c = pcnn.container(open(stock, 'rb').read())
blob = open(src, 'rb').read()
hdr, body = bytearray(blob[:64]), blob[64:]
assert zlib.crc32(body) == struct.unpack_from('<I', hdr, 0x14)[0], 'payload CRC'
assert zlib.crc32(bytes(hdr[:0x3c])) == struct.unpack_from('<I', hdr, 0x3c)[0], 'wrapper CRC'
fields, offs, k = int(os.environ.get('E7_FIELDS', 11)), {}, 0
for oi, o in enumerate(c['outputs']):
    for an in range(o[2] // fields):
        if k < len(A) and A[k]:
            offs[(oi, an * fields + 4)] = A[k]
        k += 1
assert k == len(A), 'model has %d box sizes, %d offsets given' % (k, len(A))
nb = head_bias.apply_offsets(body, c['outputs'], offs)
struct.pack_into('<I', hdr, 0x14, zlib.crc32(nb))
struct.pack_into('<I', hdr, 0x3c, zlib.crc32(bytes(hdr[:0x3c])))
open(dst, 'wb').write(bytes(hdr) + nb)
print('wrote', dst, 'bytes changed in payload:', sum(a != b for a, b in zip(body, nb)))
