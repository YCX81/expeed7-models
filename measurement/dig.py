# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
import sys, json
from collections import defaultdict, Counter
import numpy as np
import analyze
d = json.load(open(sys.argv[1])); job = d['job']
cond = sys.argv[2] if len(sys.argv) > 2 else 'clean'
G = defaultdict(list)
for r in d['records']:
    if r['cond'] == cond: G[r['model']].append(r)
for m, recs in G.items():
    # AP ignoring small subjects (mark small GT as ignore)
    rr = []
    for r in recs:
        r2 = dict(r); r2['gt'] = [g[:4] + [1 if (g[4] or analyze.size_class(g) == 'small') else 0] for g in r['gt']]; rr.append(r2)
    ap, n = analyze.ap_pointing(rr)
    # per class: camera dets on-subject / off-subject on positives, count on negatives, rank quantiles of on-subject
    on = defaultdict(list); off = Counter(); neg = Counter()
    for r in recs:
        for x in r['cam']:
            if r['pos']:
                if any(analyze.inside(x, g) for g in r['gt']): on[x[5]].append(x[4])
                else: off[x[5]] += 1
            else: neg[x[5]] += 1
    print(f'{job} {cond} {m}: AP(medium+large only, n={n}) {ap:.3f}')
    for c in sorted(set(on) | set(off) | set(neg)):
        q = np.percentile(on[c], [10, 50, 90]).astype(int).tolist() if on[c] else []
        print(f'   class {c}: on-subject {len(on[c])} rank p10/50/90 {q}  off-subject {off[c]}  on negatives {neg[c]}')
