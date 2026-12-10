# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Check that the trainable network matches the plain runner."""
import sys, time, numpy as np, torch
import runner, tnet
root, job = sys.argv[1], sys.argv[2]
c, opt = runner.load_pair(root, job)
torch.manual_seed(0)
x = torch.rand(2, 3, 256, 384)
for name, body in (('stock', c['body']), ('replacement', opt)):
    a = runner.Net(body, c['outputs'])(x)
    t = tnet.TNet(body, c['outputs'])
    print(name, 'canvas', t.fit_canvas())
    t0 = time.time()
    with torch.no_grad():
        b = t(x)
    print(name, 'max abs diff', max(float((torch.as_tensor(p) - q).abs().max()) for p, q in zip(a, b)), 'time %.1fs' % (time.time() - t0))
    assert t.to_body() == body
t0 = time.time(); y = t(x); sum(o.sum() for o in y).backward(); print('backward ok %.1fs' % (time.time() - t0), float(t.W.grad.abs().sum()))
