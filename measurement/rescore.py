# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Re-score stored benchmark records with the host's thresholds. Usage: rescore.py <out dir>"""
import sys, json, gzip, os
import numpy as np
import host, analyze
out = sys.argv[1]
def near_eye(x, r):
    g = r['gt'][0]; tol = max(4.0, 0.06 * max(g[2] - g[0], g[3] - g[1]))
    return any((x[0] - e[0]) ** 2 + (x[1] - e[1]) ** 2 <= tol * tol for e in r.get('eyes', []))
def load(n):
    p = f'{out}/{n}.json'
    return json.load(open(p)) if os.path.exists(p) else None
res = {}
for name in ('bench_700', 'bench_740', 'bench_744', 'bench_744_adj', 'bench_750', 'bench_754', 'cub_744', 'cub_744_adj', 'bench_744_p05', 'cub_744_p05'):
    d = load(name)
    if not d: continue
    job = d['job']
    modes = ['search', 'track'] + (['search_flag'] if job == '744' else [])
    acc = {}
    for r in d['records']:
        for mode in modes:
            ok = [x for x in r['cam'] if host.admitted(job, x, mode)]
            k = (r['model'], r['cond'], mode)
            if r['pos']:
                gts = [g for g in r['gt'] if not g[4]]
                if not gts: continue
                acc.setdefault(k + ('found',), []).append(any(analyze.inside(x, g) for x in ok for g in gts))
                if r.get('eyes'):
                    acc.setdefault(k + ('eye',), []).append(any(x[5] in (2, 3) and near_eye(x, r) for x in ok))
            else:
                acc.setdefault(k + ('clean',), []).append(not ok)
    res[name] = {'|'.join(k): round(100 * float(np.mean(v)), 1) for k, v in acc.items()}
    models = sorted({k[0] for k in acc})
    for mode in modes:
        for what in ('found', 'eye', 'clean'):
            for m in models:
                row = [acc.get((m, c, mode, what)) for c in ('clean', 'noise', 'dark', 'blur', 'small')]
                if row[0] is None: continue
                print('%-14s %-11s %-6s %-12s' % (name, mode, what, m), ' '.join('%5.1f' % (100 * np.mean(v)) for v in row))
json.dump(res, open(f'{out}/rescored.json', 'w'), indent=1)
