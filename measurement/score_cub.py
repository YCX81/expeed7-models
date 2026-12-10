# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
import sys, json
from collections import defaultdict
import numpy as np, analyze
d = json.load(open(sys.argv[1])); thr = d['tables']['thr']
G = defaultdict(list)
for r in d['records']: G[(r['cond'], r['model'])].append(r)
def near_eye(x, r):
    g = r['gt'][0]; tol = max(4.0, 0.06 * max(g[2] - g[0], g[3] - g[1]))
    return any((x[0] - e[0]) ** 2 + (x[1] - e[1]) ** 2 <= tol * tol for e in r['eyes'])
print('| cond | model | bird found (any) | bird found (confident) | eye found (any) | eye found (confident) | stray boxes/img (any) | median top score |')
print('|---|---|---|---|---|---|---|---|')
for cond in ['clean', 'noise', 'dark', 'blur', 'small']:
    for m in sorted({k[1] for k in G}, key=lambda m: (m != 'stock', m)):
        recs = [r for r in G[(cond, m)] if r['gt']]
        conf = lambda x: x[4] >= thr[x[5]]
        fa = np.mean([any(analyze.inside(x, r['gt'][0]) for x in r['cam']) for r in recs])
        fc = np.mean([any(conf(x) and analyze.inside(x, r['gt'][0]) for x in r['cam']) for r in recs])
        er = [r for r in recs if r['eyes']]
        ea = np.mean([any(x[5] in (2, 3) and near_eye(x, r) for x in r['cam']) for r in er])
        ec = np.mean([any(x[5] in (2, 3) and conf(x) and near_eye(x, r) for x in r['cam']) for r in er])
        stray = np.mean([sum(not analyze.inside(x, r['gt'][0]) for x in r['cam']) for r in recs])
        top = np.median([max([x[4] for x in r['cam']], default=0) for r in recs])
        print(f'| {cond} | {m} | {fa:.1%} | {fc:.1%} | {ea:.1%} | {ec:.1%} | {stray:.2f} | {top:.0f} |')
