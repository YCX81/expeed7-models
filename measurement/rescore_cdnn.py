# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Re-score the Auto-mode detector records with the host's Auto thresholds. Usage: rescore_cdnn.py <out dir>"""
import sys, json
import numpy as np
import host
out = sys.argv[1]
res = {}
for det in ('animal', 'vehicle'):
    d = json.load(open(f'{out}/cdnn_{det}.json'))
    job = 'auto_' + det
    acc = {}
    for r in d['records']:
        if r.get('run', 'sat') != 'sat': continue
        for mode in ('search', 'track'):
            ok = [x for x in r['recs'] if host.admitted(job, x, mode)]
            k = (r['model'], r['cond'], mode)
            if r['pos']:
                gts = [g for g in r['gt'] if not g[4]]
                if not gts: continue
                acc.setdefault(k + ('found',), []).append(any(g[0] <= x[0] <= g[2] and g[1] <= x[1] <= g[3] for x in ok for g in gts))
            else:
                acc.setdefault(k + ('clean',), []).append(not ok)
    res[det] = {'|'.join(k): round(100 * float(np.mean(v)), 1) for k, v in acc.items()}
    for mode in ('search', 'track'):
        for what in ('found', 'clean'):
            for m in sorted({k[0] for k in acc}):
                print('%-8s %-7s %-6s %-12s' % (det, mode, what, m), ' '.join('%5.1f' % (100 * np.mean(acc[(m, c, mode, what)])) for c in ('clean', 'noise', 'dark', 'blur', 'small')))
json.dump(res, open(f'{out}/rescored_cdnn.json', 'w'), indent=1)
