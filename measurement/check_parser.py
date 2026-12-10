# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
import json, sys, hashlib
sys.path.insert(0, '.')
import pcnn
ref = sys.argv[1]
d = json.load(open(ref + '/commands.json'))
body = open(ref + '/resource744.body.bin', 'rb').read()
ev, acts, end = pcnn.parse(body)
print('events', len(ev), len(d['events']), 'end', end, len(body))
bad = 0
for a, b in zip(ev, d['events']):
    if a[0] != b[0] or a[1] != b[1]: bad += 1; continue
    if a[1] == 'matrix':
        for k in ('flags', 'address', 'data_body_offset', 'bias_body_offset'):
            if a[2]['block'][k] != b[2]['block'][k]: bad += 1
        if a[2]['batch'] != b[2]['batch']: bad += 1
    elif a[2]['words'] != b[2]['words']: bad += 1
print('mismatches', bad)
ra = {int(k): v for k, v in d['activations'].items()}
print('activations equal', ra == acts, len(acts))
