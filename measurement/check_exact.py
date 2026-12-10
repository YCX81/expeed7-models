# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Bit-compare exact.py with the published hardware-replay head fixtures.
Usage: check_exact.py <fixtures dir> <models repo>"""
import sys, time, numpy as np, torch
import runner, exact
fix, root = sys.argv[1], sys.argv[2]
c, ob = runner.load_pair(root, '744')
net = exact.ExactNet(c['body'], c['outputs'])
for case in ('stripe', 'random'):
    raw = open(f'{fix}/{case}/input-chw-u8.bin', 'rb').read()
    exp = np.load(f'{fix}/{case}/expected.npz')
    x = torch.from_numpy(np.frombuffer(raw, np.uint8).reshape(1, 3, 256, 384).astype(np.float32) / 256)
    t = time.time(); outs = net(x); dt = time.time() - t
    for name, got in zip(('fine', 'coarse'), outs):
        e = exp[name]
        g = got[0].numpy().astype('<f2').view('<u2')
        print(case, name, 'bit differences', int((g != e.reshape(g.shape)).sum()), 'of', g.size, flush=True)
    print(case, 'seconds %.0f' % dt, flush=True)
