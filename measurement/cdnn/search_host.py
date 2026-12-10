# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Search output-layer offsets for the replacement CDNN detectors against the host's Auto thresholds
(../host.py: HOST['auto_animal'], HOST['auto_vehicle'], admitted()).

    python search_host.py OUT_DIR animal|vehicle [level ...]

Uses the cached output cells of bench_cdnn.py (integer saturate path, slope 0.125). Photos are split in two
halves (alternating in sorted id order, subject and no-subject photos separately): offsets are chosen on half A
and reported on half B and on all photos.

'search' (no subject tracked) is the primary operating point, 'track' the secondary one.
Objective on half A: mean 'search' found over the five conditions, subject to per-condition floors on the
'search' clean rate (share of no-subject photos with no admitted record):
  vehicle  level L (default 0.95, 0.96, 0.975): clean >= L in every condition
  animal   level L (default 0, 0.05, 0.10): clean >= stock's clean + L in every condition (capped at 0.99)
Environment: DARK_FLOOR=x replaces the dark-condition floor (animal: stock is nearly blind three stops under, so
its dark clean rate is a floor no working detector can match); TRACK_SLACK=x adds floors on the 'track' clean rate
of (shipped replacement's track clean - x) per condition; OUT_TAG names the result file.
Stages, each starting from the previous one, steps of 0.25 logit:
  1 one objectness offset for all four anchors
  2 objectness per (map, anchor)
  3 class offsets, one per class over all anchors
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import host
import score_cdnn as S
from cdnn_decode import decode_firmware

CONDS = S.CONDS
JOB = {'animal': 'auto_animal', 'vehicle': 'auto_vehicle'}


def keep(det, mode):
    return lambda x: host.admitted(JOB[det], x, mode)


class FastCells(S.Cells):
    """Cells with the dense output arrays cached per (model, cond, img)."""
    _dense = None

    def decode(self, model, cond, img, offsets=None):
        if self._dense is None:
            self._dense = {}
        key = (model, cond, img)
        if key not in self._dense:
            K = self.K
            outs = [np.full((2 * (5 + K), 16, 24), -20.0, np.float32), np.full((2 * (5 + K), 8, 12), -20.0, np.float32)]
            k, v = self.cells(model, cond, img)
            for m in (0, 1):
                for a in (0, 1):
                    sel = (k[:, 3] == m) & (k[:, 4] == a)
                    if sel.any():
                        outs[m][a * (5 + K):(a + 1) * (5 + K), k[sel, 5], k[sel, 6]] = v[sel].T
            self._dense[key] = outs
        outs = self._dense[key]
        if offsets:
            outs = [o.copy() for o in outs]
            for (m, a, c), dlt in offsets.items():
                pl = outs[m][a * (5 + self.K) + c]
                pl[pl > -19] += dlt
        dets, _ = decode_firmware(outs, self.tab)
        return [[d['cx'], d['cy'], d['w'], d['h'], d['score'], d['cls'], int(d['effective'])] for d in dets]


def table(C, det, model, off, imgs=None, conds=CONDS):
    """{cond: {mode: (found, clean)}}"""
    out = {}
    for c in conds:
        recs = C.run(model, c, off, imgs)
        out[c] = {m: S.rates(recs, keep(det, m))[:2] for m in ('search', 'track')}
    return out


def fmt(t, mode='search'):
    return ' '.join('%4.1f/%4.1f' % (100 * t[c][mode][0], 100 * t[c][mode][1]) for c in t)


def all_obj(d):
    return {(m, a, 4): d for m in (0, 1) for a in (0, 1)}


def main():
    outdir, det = sys.argv[1:3]
    levels = [float(v) for v in sys.argv[3:]] or ([0.95, 0.96, 0.975] if det == 'vehicle' else [0.0, 0.05, 0.10])
    data = json.load(open(os.path.join(outdir, 'cdnn_%s.json' % det)))
    C = FastCells(os.path.join(outdir, 'cdnn_%s_cells.npz' % det), det, data)
    imgs = sorted({i for (c, i) in C.meta})
    pos = [i for i in imgs if C.meta[('clean', i)][0]]; neg = [i for i in imgs if not C.meta[('clean', i)][0]]
    A, B = set(pos[0::2] + neg[0::2]), set(pos[1::2] + neg[1::2])
    print('# %s  (found/clean %%, columns %s)' % (det, ' '.join(CONDS)))
    base = {}
    for nm, s in (('A', A), ('B', B), ('all', None)):
        for model in ('stock', 'opt'):
            t = table(C, det, model, None, s); base[(nm, model)] = t
            print('%-3s %-5s search %s | track %s' % (nm, model, fmt(t), fmt(t, 'track')), flush=True)
    print('\n## one objectness offset for all anchors (all photos)')
    for d in (() if os.environ.get('OUT_TAG') else (-1.5, -1.25, -1.0, -0.75, -0.5, -0.25, 0.25, 0.5, 0.75, 1.0)):
        t = table(C, det, 'opt', all_obj(d))
        print('%+5.2f search %s | track %s' % (d, fmt(t), fmt(t, 'track')), flush=True)
    result = {}
    for L in levels:
        if det == 'vehicle':
            floor = {c: L for c in CONDS}
        else:
            floor = {c: min(0.99, base[('A', 'stock')][c]['search'][1] + L) for c in CONDS}

        if os.environ.get('DARK_FLOOR'):
            floor['dark'] = float(os.environ['DARK_FLOOR'])
        tfloor = {c: 0.0 for c in CONDS}
        if os.environ.get('TRACK_SLACK'):
            tfloor = {c: base[('A', 'opt')][c]['track'][1] - float(os.environ['TRACK_SLACK']) for c in CONDS}

        def objective(off):
            t = table(C, det, 'opt', off, A)
            viol = sum(max(0.0, floor[c] - t[c]['search'][1]) + max(0.0, tfloor[c] - t[c]['track'][1]) for c in CONDS)
            if viol > 0:
                return -1 - viol
            return float(np.mean([t[c]['search'][0] for c in CONDS]))

        def climb(off, cur, params, rounds=3):
            for _ in range(rounds):
                changed = False
                for p in params:
                    for d in (0.25, -0.25):
                        t = dict(off)
                        for q in p:
                            t[q] = t.get(q, 0) + d
                        if any(abs(v) > 2.5 for v in t.values()):
                            continue
                        o = objective(t)
                        if o > cur + 1e-9:
                            off, cur, changed = t, o, True
                            break
                if not changed:
                    break
            return off, cur
        print('\n## level %.3f  floors %s  track floors %s' % (L, {c: round(v, 3) for c, v in floor.items()},
                                                             {c: round(v, 3) for c, v in tfloor.items()}), flush=True)
        cur, d0 = max((objective(all_obj(d)), d) for d in np.arange(-2.0, 1.51, 0.25))
        off = all_obj(float(d0))
        stages = [('1 uniform objectness', None),
                  ('2 objectness per anchor', [[(m, a, 4)] for m in (0, 1) for a in (0, 1)]),
                  ('3 + class offsets', [[(m, a, 5 + k) for m in (0, 1) for a in (0, 1)] for k in range(C.K)])]
        for name, params in stages:
            if params:
                off, cur = climb(off, cur, params)
            clean_off = {k: v for k, v in off.items() if v}
            print('stage %s: offsets %s  objective(A) %.4f' % (name, clean_off, cur))
            for nm, s in (('A', A), ('B', B), ('all', None)):
                t = table(C, det, 'opt', clean_off, s)
                print('   %-3s search %s | track %s' % (nm, fmt(t), fmt(t, 'track')), flush=True)
            result['%g|%s' % (L, name)] = {'%d,%d,%d' % k: v for k, v in clean_off.items()}
    json.dump(result, open(os.path.join(outdir, 'cdnn_%s_host_search%s.json' % (det, os.environ.get('OUT_TAG', ''))), 'w'), indent=1)


if __name__ == '__main__':
    main()
