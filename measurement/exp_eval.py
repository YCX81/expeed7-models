# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Quick comparison of model bodies on the fixed evaluation subset.
Usage: exp_eval.py <job> name=path ...   (path: raw body file, or 'stock', or a variant file name)"""
import sys, os, json, torch
import evalkit, runner
job = sys.argv[1]
torch.set_num_threads(4)
S = evalkit.Set(job, cub_n=150 if job == '744' else 0)
for spec in sys.argv[2:]:
    name, path = spec.split('=')
    if path == 'stock':
        body = S.stock_body
    elif path.endswith('.body'):
        body = open(path, 'rb').read()
    else:
        body = runner.load_pair(evalkit.ROOT, job, path)[1]
    H = S.heads(body)
    F = S.T.fields
    for off in [float(v) for v in os.environ.get('E7_OFFS', '0').split(',')]:
        def tr(h, off=off):
            for a in h:
                a[4::F] += off
            return h
        print(job, name, 'offset %+.2f' % off, evalkit.fmt(S.score(H, tr if off else None)), flush=True)
