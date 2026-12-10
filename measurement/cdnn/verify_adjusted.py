# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Run an adjusted CDNN asset through the integer path on the full benchmark set and score stock / replacement /
adjusted side by side at the host's Auto thresholds (../host.py).

    python verify_adjusted.py animal|vehicle ADJUSTED.BIN OUT_DIR [threads=2]

Needs OUT_DIR/cdnn_<det>.json from bench_cdnn.py (stock and replacement records for the saturate and wrap runs at
slope 0.125 are taken from it). Computed here:
  adjusted file : saturate, slope 0.125, all five conditions; wrap, clean and dark
  all three     : saturate at slope 0.1 and 0.14, clean and dark (robustness to the inferred slope)
Writes OUT_DIR/cdnn_<det>_adj.json (records of everything computed here) and prints the tables.
"""
import json, os, sys, time
import numpy as np, torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import host
import bench_cdnn as Bn
import score_cdnn as S
from cdnn_model import load_asset
from cdnn_decode import load_tables, decode_firmware

CONDS = S.CONDS
JOB = {'animal': 'auto_animal', 'vehicle': 'auto_vehicle'}
SUB = {'animal': ['birds', 'four-legged'], 'vehicle': ['airplanes', 'cars', 'two-wheelers', 'buses+trains']}


def keep(det, mode):
    return lambda x: host.admitted(JOB[det], x, mode)


def main():
    det, adj_path, outdir = sys.argv[1:4]
    torch.set_num_threads(int(sys.argv[4]) if len(sys.argv) > 4 else 2)
    data = json.load(open(os.path.join(outdir, 'cdnn_%s.json' % det)))
    pos, neg, images, by_img, pos_ids, names = Bn.select(det, data['n_pos'], data['n_neg'])
    tab = load_tables(det)
    paths = dict(stock=os.path.join(Bn.REPO, Bn.ASSETS[det]['stock']), opt=os.path.join(Bn.REPO, Bn.ASSETS[det]['opt']),
                 adj=adj_path)
    # (model, run name, slope, mode, conditions)
    jobs = [('adj', 'sat', 0.125, 'saturate', CONDS), ('adj', 'wrap', 0.125, 'wrap', ['clean', 'dark'])]
    for m in ('stock', 'opt', 'adj'):
        jobs += [(m, 'sat_s0.1', 0.1, 'saturate', ['clean', 'dark']), (m, 'sat_s0.14', 0.14, 'saturate', ['clean', 'dark'])]
    nets = {(m, sl): load_asset(paths[m], leaky=sl) for m, _, sl, _, _ in jobs}
    records, over = [], 0
    items = [(i, 1) for i in pos] + [(i, 0) for i in neg]
    t0 = time.time()
    for s in range(0, len(items), 16):
        prepared = [(iid, p) + Bn.prepare(iid, images, by_img, pos_ids, names) for iid, p in items[s:s + 16]]
        for cond in CONDS:
            xs, meta = [], []
            for iid, p, im, g in prepared:
                arr, sc, (ox, oy) = Bn.degrade(im, cond, np.random.default_rng(iid))
                xs.append(arr.transpose(2, 0, 1))
                meta.append([[round(b[0] * sc + ox, 1), round(b[1] * sc + oy, 1), round(b[2] * sc + ox, 1),
                              round(b[3] * sc + oy, 1), b[4], b[5]] for b in g])
            x = np.ascontiguousarray(np.stack(xs)).astype(np.uint8)
            for m, run, sl, mode, conds in jobs:
                if cond not in conds:
                    continue
                outs, stats = nets[(m, sl)].forward_int(x, mode=mode)
                if m == 'adj' and run == 'sat':
                    over += sum(st['acc32'] for st in stats.values())
                for k, (iid, p, im, g) in enumerate(prepared):
                    dets, _ = decode_firmware([o[k] for o in outs], tab)
                    records.append(dict(img=iid, pos=p, cond=cond, model=m, run=run, gt=meta[k],
                                        recs=[[d['cx'], d['cy'], d['w'], d['h'], d['score'], d['cls'], int(d['effective'])] for d in dets]))
        if s % 160 == 0:
            print(det, s, len(items), '%.0fs' % (time.time() - t0), flush=True)
    json.dump(dict(det=det, adjusted=adj_path, records=records), open(os.path.join(outdir, 'cdnn_%s_adj.json' % det), 'w'))
    print('adjusted file, saturate run: accumulator values outside int32 over all layers and photos: %d' % over)
    G = {}
    for r in data['records'] + records:
        G.setdefault((r['run'], r['cond'], r['model']), []).append(r)
    label = dict(stock='stock', opt='replacement', adj='adjusted')
    for mode in ('search', 'track'):
        print('\n## %s, host threshold "%s": found / clean (%%), integer saturate, slope 0.125' % (det, mode))
        print('| model | ' + ' | '.join(CONDS) + ' |')
        print('|---|' + '---|' * len(CONDS))
        for m in ('stock', 'opt', 'adj'):
            row = []
            for c in CONDS:
                f, cl, _, _ = S.rates(G[('sat', c, m)], keep(det, mode))
                row.append('%.1f / %.1f' % (100 * f, 100 * cl))
            print('| %s | %s |' % (label[m], ' | '.join(row)))
        print('\nsub-groups, found (%%) in %s' % ' / '.join(CONDS))
        print('| model | ' + ' | '.join('%s (n=%d)' % (g, S.rates(G[('sat', 'clean', 'stock')], S.eff, S.GROUPS[det][g])[2]) for g in SUB[det]) + ' |')
        print('|---|' + '---|' * len(SUB[det]))
        for m in ('stock', 'opt', 'adj'):
            print('| %s | %s |' % (label[m], ' | '.join(
                ' / '.join('%.0f' % (100 * S.rates(G[('sat', c, m)], keep(det, mode), S.GROUPS[det][g])[0]) for c in CONDS) for g in SUB[det])))
    print('\n## %s robustness: found / clean (%%) at "search" (and "track"), clean and dark photos' % det)
    print('| assumption | model | clean photos | dark photos |')
    print('|---|---|---|---|')
    for run, name in (('sat', 'slope 0.125, saturate'), ('sat_s0.1', 'slope 0.1'), ('sat_s0.14', 'slope 0.14'), ('wrap', 'slope 0.125, wrap-around')):
        for m in ('stock', 'opt', 'adj'):
            row = []
            for c in ('clean', 'dark'):
                f, cl, _, _ = S.rates(G[(run, c, m)], keep(det, 'search'))
                f2, cl2, _, _ = S.rates(G[(run, c, m)], keep(det, 'track'))
                row.append('%.1f / %.1f (%.1f / %.1f)' % (100 * f, 100 * cl, 100 * f2, 100 * cl2))
            print('| %s | %s | %s |' % (name, label[m], ' | '.join(row)))
    print('done %.0fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
