# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Matched-false-positive comparison: lower/raise one uniform rank threshold per
model until the share of clean negative frames equals stock's at its stored
thresholds, then compare how often the subject is found.
Usage: matched.py <bench json> [cond]"""
import sys, json
from collections import defaultdict
import analyze
d = json.load(open(sys.argv[1])); cond = sys.argv[2] if len(sys.argv) > 2 else 'clean'
thr = d['tables']['thr']; job = d['job']
G = defaultdict(list)
for r in d['records']:
    if r['cond'] == cond: G[r['model']].append(r)
def stats(recs, keep):
    pos = [r for r in recs if r['pos'] and any(not g[4] for g in r['gt'])]; neg = [r for r in recs if not r['pos']]
    found = sum(any(keep(x) and any(analyze.inside(x, g) for g in r['gt'] if not g[4]) for x in r['cam']) for r in pos) / len(pos)
    clean = sum(not any(keep(x) for x in r['cam']) for r in neg) / len(neg)
    return found, clean
conf = lambda x: x[4] >= thr[min(x[5], len(thr) - 1)]
f0, c0 = stats(G['stock'], conf)
print(f'{job} {cond}: stock at stored thresholds: found {f0:.1%}, clean negatives {c0:.1%}')
for m, recs in G.items():
    best = None
    for t in range(1000, 290, -5):
        f, c = stats(recs, lambda x: x[4] >= t)
        if c >= c0: best = (t, f, c)
        else: break
    print(f'   {m}: uniform threshold {best[0]} -> found {best[1]:.1%} at clean negatives {best[2]:.1%}' if best else f'   {m}: cannot reach')
