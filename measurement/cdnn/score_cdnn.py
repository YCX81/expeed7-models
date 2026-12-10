# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Score bench_cdnn.py output (same hit test as ../analyze.py: a record is on the subject when its centre lies
inside a labelled, non-crowd box of the target categories).

    python score_cdnn.py OUT_DIR [summary.json]         # expects OUT_DIR/cdnn_{animal,vehicle}.json (+ _cells.npz)
    python score_cdnn.py OUT_DIR --greedy animal|vehicle T_CLEAN T_DARK
        per-channel offset search on half of the photos (maximise mean found in clean + dark, subject to the
        no-subject clean rate >= T_CLEAN in the clean condition and >= T_DARK in dark), checked on the other half

Definitions
  record       one of the <= 16 records decode_firmware exports (objectness >= 0.3, objectness x class
               probability >= 0.5, score = position in the camera's Cv table, floored at cv_thr-1).
  found-any    share of subject photos with >= 1 record on a subject, at any score.
  found        the same counting only records with score >= ClassEffectiveTh[class] (decode_firmware's
               'effective' flag: animal 941 for classes 0,1,6,7 and 801 for the rest; vehicle 981 for all).
               That table is handed to the host with the records; which cut the host applies in which state
               is not traced, so this is "the threshold stored with the detector", not a proven camera rule.
  clean        share of no-subject photos with no effective record; clean-any: with no record at all.
  matched      the replacement's cut is moved by one offset d for all classes (score >= ClassEffectiveTh + d)
               to the most permissive d at which its clean rate is >= stock's clean rate at d = 0.
  size         per labelled subject, box area as a share of the 384x256 frame *as presented* (so in the
               'small' condition every subject is 1/9 of its original area).
"""
import json, os, sys
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cdnn_decode import load_tables, decode_firmware

CONDS = ['clean', 'noise', 'dark', 'blur', 'small']
GROUPS = {
    'animal': {'all': None, 'birds': ['bird'],
               'four-legged': ['cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe']},
    'vehicle': {'all': None, 'airplanes': ['airplane'], 'cars': ['car'], 'two-wheelers': ['motorcycle', 'bicycle'],
                'buses+trains': ['bus', 'train']},
}
SIZES = [('<2%', 0, 0.02), ('2-10%', 0.02, 0.10), ('>10%', 0.10, 9)]


def inside(d, g):
    return g[0] <= d[0] <= g[2] and g[1] <= d[1] <= g[3]


def eff(d):
    return bool(d[6])


def anyscore(d):
    return True


def subjects(r, cats=None):
    return [g for g in r['gt'] if not g[4] and (cats is None or g[5] in cats)]


def photo_found(r, keep, cats=None):
    S = subjects(r, cats)
    return any(keep(d) and any(inside(d, g) for g in S) for d in r['recs'])


def rates(recs, keep, cats=None):
    """(found, clean, n_pos, n_neg) for one (cond, model, run) group."""
    pos = [r for r in recs if r['pos'] and subjects(r, cats)]
    neg = [r for r in recs if not r['pos']]
    f = sum(photo_found(r, keep, cats) for r in pos) / max(len(pos), 1)
    c = sum(not any(keep(d) for d in r['recs']) for r in neg) / max(len(neg), 1)
    return f, c, len(pos), len(neg)


def summarize(recs, det):
    out = {}
    for gname, cats in GROUPS[det].items():
        f, c, npos, nneg = rates(recs, eff, cats)
        fa, ca, _, _ = rates(recs, anyscore, cats)
        out[gname] = dict(found=f, found_any=fa, n=npos)
        if cats is None:
            out['clean'], out['clean_any'], out['n_neg'] = c, ca, nneg
    pos = [r for r in recs if r['pos'] and subjects(r)]
    neg = [r for r in recs if not r['pos']]
    out['neg_recs_eff'] = sum(sum(eff(d) for d in r['recs']) for r in neg) / max(len(neg), 1)
    out['neg_recs_any'] = sum(len(r['recs']) for r in neg) / max(len(neg), 1)
    # records on subject photos that sit on no labelled target box at all (crowd boxes count as labelled)
    out['pos_off_eff'] = sum(sum(eff(d) and not any(inside(d, g) for g in r['gt']) for d in r['recs']) for r in pos) / max(len(pos), 1)
    out['pos_off_any'] = sum(sum(not any(inside(d, g) for g in r['gt']) for d in r['recs']) for r in pos) / max(len(pos), 1)
    # per-subject recall by size
    tot, hit = defaultdict(int), defaultdict(int)
    for r in pos:
        E = [d for d in r['recs'] if eff(d)]
        for g in subjects(r):
            fr = (g[2] - g[0]) * (g[3] - g[1]) / (384 * 256)
            nm = [n for n, lo, hi in SIZES if lo <= fr < hi][0]
            tot[nm] += 1
            hit[nm] += any(inside(d, g) for d in E)
    out['size'] = {n: dict(found=hit[n] / tot[n] if tot[n] else None, n=tot[n]) for n, _, _ in SIZES}
    # which class produced effective on-subject records: photos per class, and class x category of the smallest box hit
    cls_photos, cls_cat, neg_cls = defaultdict(int), defaultdict(lambda: defaultdict(int)), defaultdict(int)
    for r in pos:
        seen = set()
        for d in r['recs']:
            if not eff(d):
                continue
            S = [g for g in subjects(r) if inside(d, g)]
            if S:
                seen.add(d[5])
                g = min(S, key=lambda g: (g[2] - g[0]) * (g[3] - g[1]))
                cls_cat[d[5]][g[5]] += 1
        for k in seen:
            cls_photos[k] += 1
    for r in neg:
        for k in {d[5] for d in r['recs'] if eff(d)}:
            neg_cls[k] += 1
    out['cls_photos'] = {int(k): v / max(len(pos), 1) for k, v in sorted(cls_photos.items())}
    out['cls_cat'] = {int(k): dict(v) for k, v in sorted(cls_cat.items())}
    out['neg_cls_photos'] = {int(k): v / max(len(neg), 1) for k, v in sorted(neg_cls.items())}
    return out


def matched(stock, opt, eff_th):
    f0, c0, _, _ = rates(stock, eff)
    best = None
    for d in range(60, -710, -1):
        keep = lambda x, d=d: x[4] >= eff_th[x[5]] + d
        f, c, _, _ = rates(opt, keep)
        if c >= c0:
            best = (d, f, c)
        else:
            break
    return dict(stock_found=f0, stock_clean=c0, shift=best[0] if best else None,
                found=best[1] if best else None, clean=best[2] if best else None)


def paired(stock, opt, keep=eff):
    a = {r['img']: photo_found(r, keep) for r in stock if r['pos'] and subjects(r)}
    b = {r['img']: photo_found(r, keep) for r in opt if r['pos'] and subjects(r)}
    return dict(both=sum(a[i] and b[i] for i in a), only_stock=sum(a[i] and not b[i] for i in a),
                only_opt=sum(b[i] and not a[i] for i in a), neither=sum(not a[i] and not b[i] for i in a))


# ------------------------------------------------------------------ cell cache: re-decode with output offsets
class Cells:
    """Sparse output cells of the primary run. offsets: {(map, slot, channel): delta} added to the logits
    (channel 0..3 box, 4 objectness, 5+k class k) before decode_firmware. slot = anchor index within the map."""

    def __init__(self, path, det, data):
        z = np.load(path)
        self.key, self.val = z['key'], z['val']
        self.tab = load_tables(det)
        self.K = self.tab['n_class']
        self.det = det
        o = np.lexsort((self.key[:, 0], self.key[:, 1], self.key[:, 2]))
        self.key, self.val = self.key[o], self.val[o]
        self.idx = {}
        k3 = self.key[:, [2, 1, 0]]
        ch = np.nonzero(np.any(k3[1:] != k3[:-1], 1))[0] + 1
        st = np.concatenate([[0], ch]); en = np.concatenate([ch, [len(k3)]])
        for s, e in zip(st, en):
            self.idx[(int(k3[s, 0]), int(k3[s, 1]), int(k3[s, 2]))] = (s, e)
        self.meta = {}                                     # (cond, img) -> (pos, gt)
        for r in data['records']:
            if r['run'] == 'sat' and r['model'] == 'stock':
                self.meta[(r['cond'], r['img'])] = (r['pos'], r['gt'])
        self.models = data['models']

    def cells(self, model, cond, img):
        s, e = self.idx.get((self.models.index(model), CONDS.index(cond), img), (0, 0))
        return self.key[s:e], self.val[s:e]

    def decode(self, model, cond, img, offsets=None):
        K = self.K
        outs = [np.full((2 * (5 + K), 16, 24), -20.0, np.float32), np.full((2 * (5 + K), 8, 12), -20.0, np.float32)]
        k, v = self.cells(model, cond, img)
        for m in (0, 1):
            for a in (0, 1):
                sel = (k[:, 3] == m) & (k[:, 4] == a)
                if sel.any():
                    outs[m][a * (5 + K):(a + 1) * (5 + K), k[sel, 5], k[sel, 6]] = v[sel].T
        if offsets:
            for (m, a, c), dlt in offsets.items():
                pl = outs[m][a * (5 + K) + c]
                pl[pl > -19] += dlt
        dets, _ = decode_firmware(outs, self.tab)
        return [[d['cx'], d['cy'], d['w'], d['h'], d['score'], d['cls'], int(d['effective'])] for d in dets]

    def run(self, model, cond, offsets=None, imgs=None):
        out = []
        for (c, img), (pos, gt) in self.meta.items():
            if c != cond or (imgs is not None and img not in imgs):
                continue
            out.append(dict(img=img, pos=pos, cond=cond, model=model, gt=gt, recs=self.decode(model, cond, img, offsets)))
        return out

    # per (map, slot, class): best on-subject probability per subject photo
    def triple_stats(self, model, cond='clean'):
        K, tab = self.K, self.tab
        res = {}
        photos = [(img, gt) for (c, img), (pos, gt) in self.meta.items() if c == cond and pos and any(not g[4] for g in gt)]
        negs = [img for (c, img), (pos, gt) in self.meta.items() if c == cond and not pos]
        best = defaultdict(lambda: np.zeros((len(photos), 3)))          # triple -> per photo (p, obj, cls) of the best cell
        nbest = defaultdict(lambda: np.zeros(len(negs)))
        sig = lambda x: 1 / (1 + np.exp(-x.astype(np.float64)))
        for pi, (img, gt) in enumerate(photos):
            k, v = self.cells(model, cond, img)
            if not len(k):
                continue
            W = np.where(k[:, 3] == 0, 24, 12); H = np.where(k[:, 3] == 0, 16, 8)
            cx = (sig(v[:, 0]) + k[:, 6]) / W * 384; cy = (sig(v[:, 1]) + k[:, 5]) / H * 256
            on = np.zeros(len(k), bool)
            for g in gt:
                if not g[4]:
                    on |= (g[0] <= cx) & (cx <= g[2]) & (g[1] <= cy) & (cy <= g[3])
            obj = sig(v[:, 4])
            gate = on & (obj >= 0.3)
            for m in (0, 1):
                for a in (0, 1):
                    sel = gate & (k[:, 3] == m) & (k[:, 4] == a)
                    if not sel.any():
                        continue
                    for c in range(K):
                        cl = sig(v[sel, 5 + c]); p = obj[sel] * cl
                        j = int(np.argmax(p))
                        best[(m, a, c)][pi] = (p[j], obj[sel][j], cl[j])
        for ni, img in enumerate(negs):
            k, v = self.cells(model, cond, img)
            if not len(k):
                continue
            obj = sig(v[:, 4])
            for m in (0, 1):
                for a in (0, 1):
                    sel = (obj >= 0.3) & (k[:, 3] == m) & (k[:, 4] == a)
                    if sel.any():
                        for c in range(K):
                            nbest[(m, a, c)][ni] = float((obj[sel] * sig(v[sel, 5 + c])).max())
        for m in (0, 1):
            for a in (0, 1):
                ano = int(tab['anchor_no'][m * 2 + a])
                for c in range(K):
                    row = tab['cv_row'].get((m, ano, c))
                    b = best[(m, a, c)]; nb = nbest[(m, a, c)]
                    d = dict(table=row is not None, n=len(photos))
                    d['emit'] = float((b[:, 0] >= 0.5).mean())
                    d['neg_emit'] = float((nb >= 0.5).mean())
                    act = b[b[:, 0] >= 0.1]
                    d['active'] = len(act) / len(photos)
                    d['med_p'], d['med_obj'], d['med_cls'] = [float(np.median(act[:, i])) if len(act) else None for i in range(3)]
                    if row is not None:
                        e = int(tab['eff_th'][c])
                        p_eff = float(tab['cv'][row][e - 1])                 # score >= e  <=>  p > cv[e-1]
                        d['p_eff'] = max(p_eff, 0.5)
                        d['floor'] = int(tab['cv_thr'][row]) - 1
                        d['eff'] = float(((b[:, 0] >= 0.5) & (b[:, 0] > p_eff)).mean())
                        d['near'] = float(((b[:, 0] >= 0.25) & ~((b[:, 0] >= 0.5) & (b[:, 0] > p_eff))).mean())
                        d['neg_eff'] = float(((nb >= 0.5) & (nb > p_eff)).mean())
                    res[(m, a, c)] = d
        return res


# offsets simulated on the replacement's output logits (added before decoding); see RESULTS.md
ALL_OBJ = lambda d: {(m, a, 4): d for m in (0, 1) for a in (0, 1)}
SIMS = {
    'animal': [('objectness +0.25, all four anchors', ALL_OBJ(0.25)), ('objectness +0.5, all four anchors', ALL_OBJ(0.5)),
               ('objectness -0.25, all four anchors', ALL_OBJ(-0.25)),
               ('bird body class 6 +1 at map 1 slot 0', {(1, 0, 11): 1.0}),
               ('bird body class 6 +1.5 at map 1 slot 0', {(1, 0, 11): 1.5}),
               ('bird head class 7 +2 at map 0 slot 1', {(0, 1, 12): 2.0})],
    'vehicle': [('objectness -0.25, all four anchors', ALL_OBJ(-0.25)), ('objectness -0.5, all four anchors', ALL_OBJ(-0.5)),
                ('objectness +0.25, all four anchors', ALL_OBJ(0.25)),
                ('objectness -1 on the 11 px anchor only', {(0, 0, 4): -1.0}),
                ('two-wheeler class 1 -1, all anchors', {(m, a, 6): -1.0 for m in (0, 1) for a in (0, 1)})],
}


def sim_tables(C, det, summary):
    print('\n## simulated offsets on the replacement output logits (found / clean; run = sat)')
    gs = [g for g in GROUPS[det] if g != 'all']
    print('| variant | ' + ' | '.join(CONDS) + ' | clean-cond: ' + ', '.join(gs) + ' | dark: ' + ', '.join(gs) + ' |')
    print('|---|' + '---|' * (len(CONDS) + 2))
    rows = [('stock', 'stock', None), ('replacement as shipped', 'opt', None)] + [(n, 'opt', o) for n, o in SIMS[det]]
    summary['sims'] = {}
    for name, model, off in rows:
        cells, grp, js = [], {}, {}
        for cond in CONDS:
            recs = C.run(model, cond, off)
            f, c, _, _ = rates(recs, eff)
            cells.append('%.1f / %.1f' % (100 * f, 100 * c))
            js[cond] = dict(found=f, clean=c)
            if cond in ('clean', 'dark'):
                grp[cond] = ', '.join('%.0f' % (100 * rates(recs, eff, GROUPS[det][g])[0]) for g in gs)
        summary['sims'][name] = js
        print('| %s | %s | %s | %s |' % (name, ' | '.join(cells), grp['clean'], grp['dark']))


def greedy(outdir, det, T1, T2):
    data = json.load(open(os.path.join(outdir, 'cdnn_%s.json' % det)))
    C = Cells(os.path.join(outdir, 'cdnn_%s_cells.npz' % det), det, data)
    imgs = sorted({i for (c, i) in C.meta})
    pos = [i for i in imgs if C.meta[('clean', i)][0]]; neg = [i for i in imgs if not C.meta[('clean', i)][0]]
    A, B = set(pos[0::2] + neg[0::2]), set(pos[1::2] + neg[1::2])

    def ev(off, imgs, model='opt'):
        return {c: rates(C.run(model, c, off, imgs), eff)[:2] for c in ('clean', 'dark')}

    def obj(r):
        if r['clean'][1] < T1 or r['dark'][1] < T2:
            return -1 + min(r['clean'][1] - T1, 0) + min(r['dark'][1] - T2, 0)
        return (r['clean'][0] + r['dark'][0]) / 2
    params = [(m, a, 4) for m in (0, 1) for a in (0, 1)]
    params += [(m, a, 5 + k) for m in (0, 1) for a in (0, 1) for k in range(C.K)
               if (m, int(C.tab['anchor_no'][m * 2 + a]), k) in C.tab['cv_row']]
    best = max((obj(ev(ALL_OBJ(d), A)), d) for d in (-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1.0))
    off, cur = ALL_OBJ(best[1]), best[0]
    for rnd in range(3):
        changed = False
        for p in params:
            for d in (0.5, -0.5):
                t = dict(off); t[p] = t.get(p, 0) + d
                if abs(t[p]) > 2.5:
                    continue
                o = obj(ev(t, A))
                if o > cur + 1e-9:
                    off, cur, changed = t, o, True
                    break
        if not changed:
            break
    off = {k: v for k, v in off.items() if v}
    fm = lambda r: '  '.join('%s %.1f/%.1f' % (c, 100 * v[0], 100 * v[1]) for c, v in r.items())
    print('uniform objectness start %+.2f; tuned offsets (map, slot, channel): %s' % (best[1], off))
    for nm, s in (('tune half', A), ('held-out half', B), ('all', None)):
        print(nm, '| stock', fm(ev(None, s, 'stock')), '| replacement', fm(ev(None, s)),
              '| uniform', fm(ev(ALL_OBJ(best[1]), s)), '| tuned', fm(ev(off, s)))


def pct(v):
    return '  n/a' if v is None else '%5.1f%%' % (100 * v)


def main():
    outdir = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == '--greedy':
        return greedy(outdir, sys.argv[3], float(sys.argv[4]), float(sys.argv[5]))
    summary = {}
    for det in ('animal', 'vehicle'):
        data = json.load(open(os.path.join(outdir, 'cdnn_%s.json' % det)))
        eff_th = data['eff_th']
        G = defaultdict(list)
        for r in data['records']:
            G[(r['run'], r['cond'], r['model'])].append(r)
        S = {k: summarize(v, det) for k, v in G.items()}
        summary[det] = dict(eff_th=eff_th, seconds=data['seconds'],
                            groups={'|'.join(k): v for k, v in S.items()}, matched={}, paired={})
        print('\n# %s   ClassEffectiveTh %s   runtime %s' % (det, eff_th, {k: round(v) for k, v in data['seconds'].items()}))
        for run in ('sat', 'wrap', 'float', 'sat_s0.1'):
            print('\n## run = %s' % run)
            print('| cond | model | found | found-any | clean | clean-any | eff recs/no-subject photo | off-subject eff recs/subject photo | '
                  + ' | '.join('%s found (n)' % g for g in GROUPS[det] if g != 'all') + ' | size <2% / 2-10% / >10% (n) |')
            print('|' + '---|' * (9 + len(GROUPS[det]) - 1))
            for cond in CONDS:
                for model in data['models']:
                    s = S.get((run, cond, model))
                    if s is None:
                        continue
                    sz = s['size']
                    print('| %s | %s | %s | %s | %s | %s | %.3f | %.3f | ' % (
                        cond, model, pct(s['all']['found']), pct(s['all']['found_any']), pct(s['clean']), pct(s['clean_any']),
                        s['neg_recs_eff'], s['pos_off_eff'])
                          + ' | '.join('%s (%d)' % (pct(s[g]['found']), s[g]['n']) for g in GROUPS[det] if g != 'all')
                          + ' | %s / %s / %s (%d/%d/%d) |' % (pct(sz['<2%']['found']), pct(sz['2-10%']['found']), pct(sz['>10%']['found']),
                                                              sz['<2%']['n'], sz['2-10%']['n'], sz['>10%']['n']))
        print('\n## matched comparison and paired counts (run = sat)')
        print('| cond | stock found | stock clean | replacement found at its own cut | shift d | replacement found at matched cut | its clean | only stock / only replacement / both / neither |')
        print('|---|---|---|---|---|---|---|---|')
        for cond in CONDS:
            m = matched(G[('sat', cond, 'stock')], G[('sat', cond, 'opt')], eff_th)
            p = paired(G[('sat', cond, 'stock')], G[('sat', cond, 'opt')])
            summary[det]['matched'][cond] = m; summary[det]['paired'][cond] = p
            print('| %s | %s | %s | %s | %s | %s | %s | %d / %d / %d / %d |' % (
                cond, pct(m['stock_found']), pct(m['stock_clean']), pct(S[('sat', cond, 'opt')]['all']['found']), m['shift'],
                pct(m['found']), pct(m['clean']), p['only_stock'], p['only_opt'], p['both'], p['neither']))
        print('\n## trade-off when one offset d is added to every class threshold (run = sat, found / clean)')
        for cond in ('clean', 'dark'):
            for model in data['models']:
                row = []
                for d in (-700, -40, -20, -10, -5, 0, 5, 10, 15, 18):
                    f, c, _, _ = rates(G[('sat', cond, model)], lambda x, d=d: x[4] >= eff_th[x[5]] + d)
                    row.append('%+d: %.1f/%.1f' % (d, 100 * f, 100 * c))
                print('%s %s  %s' % (cond, model, '   '.join(row)))
        print('\n## which class produced effective on-subject records (run = sat; share of subject photos; then class x category counts)')
        for cond in ('clean', 'dark'):
            for model in data['models']:
                s = S[('sat', cond, model)]
                print('%s %s: on subject %s | no-subject photos with an effective record by class %s' % (
                    cond, model, {k: round(v, 3) for k, v in s['cls_photos'].items()}, {k: round(v, 3) for k, v in s['neg_cls_photos'].items()}))
                if cond == 'clean':
                    for k, v in s['cls_cat'].items():
                        print('     class %d: %s' % (k, v))
        cpath = os.path.join(outdir, 'cdnn_%s_cells.npz' % det)
        if os.path.exists(cpath):
            C = Cells(cpath, det, data)
            # self-check: re-decoding the cache without offsets must reproduce the stored records
            for model in data['models']:
                a = {r['img']: r['recs'] for r in C.run(model, 'clean')}
                b = {r['img']: r['recs'] for r in G[('sat', 'clean', model)]}
                bad = sum(a[i] != b[i] for i in b)
                print('cache self-check %s %s: %d of %d photos differ' % (det, model, bad, len(b)))
            print('\n## per (map, anchor slot, class), clean subject photos: best on-subject objectness x class probability per photo')
            print('active = share of photos with best p >= 0.1; emit = p >= 0.5; eff = score >= ClassEffectiveTh; near = p >= 0.25 but not effective;')
            print('p_eff = probability needed for an effective score; floor = lowest score an emitted record gets; neg = same on no-subject photos')
            ts = {m: C.triple_stats(m) for m in data['models']}
            summary[det]['triples'] = {m: {'%d,%d,%d' % k: v for k, v in t.items()} for m, t in ts.items()}
            print('| map | slot | class | table | p_eff | floor | stock active/emit/eff/near | repl active/emit/eff/near | stock med p (obj, cls) | repl med p (obj, cls) | neg emit/eff stock | neg emit/eff repl |')
            print('|---|---|---|---|---|---|---|---|---|---|---|---|')
            f = lambda v: '-' if v is None else '%.2f' % v
            for k in sorted(ts['stock']):
                a, b = ts['stock'][k], ts['opt'][k]
                if max(a['active'], b['active']) < 0.01 and not a['table']:
                    continue
                print('| %d | %d | %d | %s | %s | %s | %s/%s/%s/%s | %s/%s/%s/%s | %s (%s, %s) | %s (%s, %s) | %s/%s | %s/%s |' % (
                    k[0], k[1], k[2], 'yes' if a['table'] else 'NO', f(a.get('p_eff')), a.get('floor', '-'),
                    f(a['active']), f(a['emit']), f(a.get('eff')), f(a.get('near')),
                    f(b['active']), f(b['emit']), f(b.get('eff')), f(b.get('near')),
                    f(a['med_p']), f(a['med_obj']), f(a['med_cls']), f(b['med_p']), f(b['med_obj']), f(b['med_cls']),
                    f(a['neg_emit']), f(a.get('neg_eff')), f(b['neg_emit']), f(b.get('neg_eff'))))
            sim_tables(C, det, summary[det])
    if len(sys.argv) > 2:
        json.dump(summary, open(sys.argv[2], 'w'), indent=1)


if __name__ == '__main__':
    main()
