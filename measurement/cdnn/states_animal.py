# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""The signal-processor animal detector at every host state that uses it.

The same file serves Subject detection = Auto (bodies and heads need 950 when nothing is tracked) and
Subject detection = Animal in stills while AF is held (classes 0, 1 need 900; classes 6, 7 need 800),
and 800 for every class once a subject is tracked.
Usage: states_animal.py OUT_DIR   (needs bench_cdnn.py animal output and its cell cache in OUT_DIR)
"""
import json, os, sys, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import score_cdnn as S
import search_host as H

E = 801
EXT = [8, 8, 1, 1, 1, 1, 8, 8, 1, 1]
STATES = {'auto': [950, 950, E, E, E, E, 950, 950, E, E], 'animal': [900, 900, E, E, E, E, 800, 800, E, E],
          'tracked': [800] * 10}
CONDS = S.CONDS


def keep(th):
    return lambda x: x[4] >= th[int(x[5])] and max(x[2], x[3]) >= EXT[int(x[5])]


def table(C, model, off):
    out = {}
    for c in CONDS:
        recs = C.run(model, c, off)
        out[c] = {s: S.rates(recs, keep(t))[:2] for s, t in STATES.items()}
    return out


def line(t, s):
    f = np.mean([t[c][s][0] for c in CONDS]); k = np.mean([t[c][s][1] for c in CONDS])
    return '%4.1f/%4.1f (good light %4.1f/%4.1f, dark %4.1f/%4.1f)' % (
        100 * f, 100 * k, 100 * t['clean'][s][0], 100 * t['clean'][s][1], 100 * t['dark'][s][0], 100 * t['dark'][s][1])


def main():
    outdir = sys.argv[1]
    data = json.load(open(os.path.join(outdir, 'cdnn_animal.json')))
    C = H.FastCells(os.path.join(outdir, 'cdnn_animal_cells.npz'), 'animal', data)
    cands = {'stock': ('stock', None), 'upstream': ('opt', None),
             'cautious (+.75,+.75,0,+.25)': ('opt', {(0, 0, 4): .75, (0, 1, 4): .75, (1, 1, 4): .25})}
    for d in (-1.0, -0.75, -0.5, -0.25, 0.25, 0.5):
        cands['presence %+.2f' % d] = ('opt', H.all_obj(d))
    # presence raised, bird classes (6, 7: admitted at 800 under Animal) lowered
    for d, b in itertools.product((0.25, 0.5, 0.75), (-0.5, -1.0, -1.5)):
        o = H.all_obj(d)
        for m in (0, 1):
            for a in (0, 1):
                o[(m, a, 5 + 6)] = b; o[(m, a, 5 + 7)] = b
        cands['presence %+.2f, bird classes %+.2f' % (d, b)] = ('opt', o)
    # presence lowered, animal body/head classes (0, 1) lowered further / raised
    for d, b in itertools.product((-0.5, 0.0, 0.5), (-0.5, 0.5)):
        o = H.all_obj(d) if d else {}
        for m in (0, 1):
            for a in (0, 1):
                o[(m, a, 5 + 0)] = b; o[(m, a, 5 + 1)] = b
        cands['presence %+.2f, classes 0,1 %+.2f' % (d, b)] = ('opt', o)
    res = {}
    for name, (model, off) in cands.items():
        t = table(C, model, off)
        res[name] = {c: {s: [round(100 * v, 1) for v in t[c][s]] for s in STATES} for c in CONDS}
        print(name, flush=True)
        for s in STATES:
            print('   %-8s' % s, line(t, s), flush=True)
    json.dump(res, open(os.path.join(outdir, 'cdnn_animal_states.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
