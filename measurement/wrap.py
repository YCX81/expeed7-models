# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Package a tuned model body in the same 64-byte wrapper as an existing replacement
file (both CRC-32 fields recomputed). Usage: wrap.py <template Z8M1 file> <body file> <output file>"""
import sys, struct, zlib
tpl, bodyf, dst = sys.argv[1:4]
blob = open(tpl, 'rb').read()
body = open(bodyf, 'rb').read()
assert blob[:4] == b'Z8M1' and len(body) == len(blob) - 64, 'body must be the same size as the template payload'
hdr = bytearray(blob[:64])
struct.pack_into('<I', hdr, 0x14, zlib.crc32(body))
struct.pack_into('<I', hdr, 0x3c, zlib.crc32(bytes(hdr[:0x3c])))
open(dst, 'wb').write(bytes(hdr) + body)
print('wrote', dst, 'payload bytes changed:', sum(a != b for a, b in zip(blob[64:], body)))
