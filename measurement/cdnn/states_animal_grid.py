# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Per-anchor objectness grid for the signal-processor animal detector, scored at the Auto state (950)
and the lower-threshold state (Animal setting with AF held in stills, or any tracked subject).
Photos split in halves A/B by sorted id. Usage: states_animal_grid.py OUT_DIR"""
import json, os, sys, itertools
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import states_animal as SA, score_cdnn as S, search_host as H
outdir = sys.argv[1]
data = json.load(open(os.path.join(outdir, 'cdnn_animal.json')))
C = H.FastCells(os.path.join(outdir, 'cdnn_animal_cells.npz'), 'animal', data)
ids = sorted({i for (_, i) in C.meta})
half = {i: n % 2 for n, i in enumerate(ids)}
def ev(model, off):
    out = {}
    for c in S.CONDS:
        recs = C.run(model, c, off)
        for h in (0, 1, 2):
            rr = recs if h == 2 else [r for r in recs if half[r['img']] == h]
            for s in ('auto', 'animal'):
                out[(c, h, s)] = S.rates(rr, SA.keep(SA.STATES[s]))[:2]
    return out
def show(name, t):
    m = lambda h, s, j: 100 * np.mean([t[(c, h, s)][j] for c in S.CONDS])
    print('%-28s auto %4.1f/%4.1f low %4.1f/%4.1f | good light auto %4.1f/%4.1f low %4.1f/%4.1f | dark auto %4.1f/%4.1f low %4.1f/%4.1f | A/B auto-found %4.1f %4.1f low-clean %4.1f %4.1f' % (
        name, m(2, 'auto', 0), m(2, 'auto', 1), m(2, 'animal', 0), m(2, 'animal', 1),
        *[100 * t[('clean', 2, s)][j] for s in ('auto', 'animal') for j in (0, 1)],
        *[100 * t[('dark', 2, s)][j] for s in ('auto', 'animal') for j in (0, 1)],
        m(0, 'auto', 0), m(1, 'auto', 0), m(0, 'animal', 1), m(1, 'animal', 1)), flush=True)
res = {}
show('stock', ev('stock', None)); show('upstream', ev('opt', None))
for f, c0, c1 in itertools.product((0.25, 0.5, 0.75, 1.0), (0.0, -0.25, -0.5, -0.75, -1.0, -1.5), (0.0, 0.25, 0.5)):
    off = {(0, 0, 4): f, (0, 1, 4): f, (1, 0, 4): c0, (1, 1, 4): c1}
    off = {k: v for k, v in off.items() if v}
    t = ev('opt', off); name = 'fine %+.2f c0 %+.2f c1 %+.2f' % (f, c0, c1)
    show(name, t); res[name] = {'|'.join(map(str, k)): [round(100 * x, 1) for x in v] for k, v in t.items()}
json.dump(res, open(os.path.join(outdir, 'cdnn_animal_grid.json'), 'w'))
