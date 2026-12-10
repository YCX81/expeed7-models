# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Compare the float32 runner with the published hardware-replay head outputs
(two procedural inputs shipped as data fixtures with the public reproduction).
Usage: check_fast.py <fixtures dir> <models repo>
"""
import sys, time, numpy as np, torch
import runner

torch.set_num_threads(8)
fix, root = sys.argv[1], sys.argv[2]
c, ob = runner.load_pair(root, '744')
net = runner.Net(c['body'], c['outputs'])
for case in ('stripe', 'random'):
    raw = open(f'{fix}/{case}/input-chw-u8.bin', 'rb').read()
    exp = np.load(f'{fix}/{case}/expected.npz')
    x = torch.from_numpy(np.frombuffer(raw, np.uint8).reshape(1, 3, 256, 384).astype(np.float32) / 256)
    t = time.time()
    outs = net(x)
    dt = time.time() - t
    print(case, 'fixture arrays', {k: exp[k].shape for k in exp.keys()}, 'seconds %.2f' % dt)
    for name, got in zip(('fine', 'coarse'), outs):
        ks = [k for k in exp.keys() if name in k]
        if not ks:
            continue
        e = exp[ks[0]]
        if e.dtype == np.uint16:
            e = e.view('<f2')
        e = e.astype(np.float32).reshape(got[0].shape)
        d = np.abs(got[0].numpy() - e)
        print('  %-6s max abs err %.4f  mean %.5f  value range %.2f..%.2f' % (name, d.max(), d.mean(), e.min(), e.max()))
