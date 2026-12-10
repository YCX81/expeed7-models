# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Blend stock and replacement weights (same network, so a weighted average is a
valid model) and measure each mix. Usage: exp_blend.py <job> [variant file]"""
import sys, json, torch
import evalkit, runner

job = sys.argv[1]
variant = sys.argv[2] if len(sys.argv) > 2 else None
torch.set_num_threads(4)
S = evalkit.Set(job, cub_n=150 if job == '744' else 0)
opt = runner.load_pair(evalkit.ROOT, job, variant)[1]
res = {}
for alpha in (1.0, 0.75, 0.5, 0.25, 0.0):
    body = evalkit.blend(S.stock_body, opt, alpha)
    m = S.score(S.heads(body))
    res[alpha] = m
    print(job, variant or '', 'stock share %.2f:' % alpha, evalkit.fmt(m), flush=True)
json.dump(res, open(f"{evalkit.OUT}/blend_{job}_{(variant or 'opt').split('.')[0]}.json", 'w'))
