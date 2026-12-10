# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Postprocess for the CDNN animal / vehicle detectors, following C{Animal,Vehicle}DetectionPostprocess_Main
(CDNN ELF sha256 c7787ced..., XM6 listing analysis/xm6-coverage-oct18 cdnn-f0146 / cdnn-f0160).

    tables = load_tables('animal' | 'vehicle')
    raw  = decode_raw(outs_one_image, tables, min_prob=0.01)        # un-thresholded, for AP
    dets, cands = decode_firmware(outs_one_image, tables)           # what the DSP exports (<= 16 records)

outs_one_image: [map0 [C,16,24], map1 [C,8,12]] float (network outputs, real-valued logits),
C = nAnchor * (5 + nClass) with nAnchor = 2; per anchor: tx, ty, tw, th, objectness, class logits.

All boxes are in 384x256 input pixels.
"""
import os

import numpy as np

NET_W, NET_H = 384.0, 256.0
MAX_TMP, MAX_OUT = 32, 16
_T = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cdnn_tables.npz')


def load_tables(det, path=_T):
    z = np.load(path)
    t = {k[len(det) + 1:]: z[k] for k in z.files if k.startswith(det + '_')}
    t['det'] = det
    t['n_class'] = len(t['eff_th'])
    # (map index, anchor number, class) -> row of the Cv table
    t['cv_row'] = {(int(a) >> 4, int(a) & 15, int(c)): i for i, (a, c) in enumerate(t['cv_index'])}
    # preamble of the postprocessor: first table index at which Cv >= thresholds[1] (0.5), not below ref_th-1
    thr = []
    for i, (a, c) in enumerate(t['cv_index']):
        lo = int(t['ref_th'][min(int(c), len(t['ref_th']) - 1)]) - 1
        thr.append(min(1000, max(lo, int(np.searchsorted(t['cv'][i], t['thresholds'][1], side='left')))))
    t['cv_thr'] = np.array(thr)
    return t


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.asarray(x, dtype=np.float64)))


def _grid(outs, tables):
    """Yield per (map, anchor): dict of arrays [H,W] / [K,H,W] in firmware scan order (map, anchor, y, x)."""
    K = tables['n_class']
    ga = 0
    for m, o in enumerate(outs):
        W, H, nA = [int(v) for v in tables['outmap'][m]]
        o = np.asarray(o, dtype=np.float64)
        assert o.shape == (nA * (5 + K), H, W), (o.shape, (nA * (5 + K), H, W))
        for a in range(nA):
            ano = int(tables['anchor_no'][min(ga, 3)])
            aw, ah = [float(v) for v in tables['anchors'][min(ano, 3)]]
            b = o[a * (5 + K):(a + 1) * (5 + K)]
            xs, ys = np.meshgrid(np.arange(W), np.arange(H))
            yield dict(m=m, a=a, ano=ano,
                       cx=(_sigmoid(b[0]) + xs) / W, cy=(_sigmoid(b[1]) + ys) / H,
                       w=np.exp(np.clip(b[2], -50, 50)) * aw / NET_W, h=np.exp(np.clip(b[3], -50, 50)) * ah / NET_H,
                       obj=_sigmoid(b[4]), cls=_sigmoid(b[5:]))
            ga += 1


def decode_raw(outs, tables, min_prob=0.01, restrict_to_cv_pairs=True):
    """All candidates with prob = objectness * class probability >= min_prob.

    Returns a structured array: x0,y0,x1,y1 (pixels, unclipped), prob, obj, cls (class index), map, anchor.
    restrict_to_cv_pairs: keep only the (map, anchor, class) combinations that have a Cv table, as the firmware does.
    """
    rows = []
    for g in _grid(outs, tables):
        for k in range(tables['n_class']):
            if restrict_to_cv_pairs and (g['m'], g['ano'], k) not in tables['cv_row']:
                continue
            p = g['obj'] * g['cls'][k]
            sel = p >= min_prob
            if not sel.any():
                continue
            cx, cy, w, h = g['cx'][sel] * NET_W, g['cy'][sel] * NET_H, g['w'][sel] * NET_W, g['h'][sel] * NET_H
            n = int(sel.sum())
            rows.append(np.stack([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, p[sel], g['obj'][sel],
                                  np.full(n, k), np.full(n, g['m']), np.full(n, g['ano'])], 1))
    dt = [('x0', 'f4'), ('y0', 'f4'), ('x1', 'f4'), ('y1', 'f4'), ('prob', 'f4'), ('obj', 'f4'),
          ('cls', 'i4'), ('map', 'i4'), ('anchor', 'i4')]
    if not rows:
        return np.zeros(0, dtype=dt)
    r = np.concatenate(rows)
    out = np.zeros(len(r), dtype=dt)
    for i, (nm, _) in enumerate(dt):
        out[nm] = r[:, i]
    return out[np.argsort(-out['prob'], kind='stable')]


def _score(cv_row, thr, p):
    """Binary search of prob in the 1000-entry Cv row; result = number of entries below prob, floor thr-1, cap 1000."""
    return int(min(1000, max(thr - 1, np.searchsorted(cv_row, np.float32(p), side='left'))))


def _round_away(v):
    return int(v + 0.5) if v >= 0 else int(v - 0.5)


def decode_firmware(outs, tables):
    """Follow the DSP postprocessor: objectness >= 0.3, per class prob = obj*cls >= 0.5 mapped to a 0..1000
    score through the Cv table, best class per anchor cell, at most 32 temporary candidates in scan order,
    pairwise centre-distance suppression (0.8) before sorting, sort by score, export at most 16.

    Returns (dets, cands): dets = list of dict(cx, cy, w, h, x0, y0, x1, y1, score, cls, effective) in pixels;
    cands = the temporary candidate list before suppression (dicts with normalised cx, cy, w, h, score, cls).
    'effective' = score >= ClassEffectiveTh[cls] (the table the wrapper hands to the host with the records).
    """
    th_obj, th_prob, th_sup = [float(v) for v in tables['thresholds']]
    cands = []
    full = False
    for g in _grid(outs, tables):
        if full:
            break
        H, W = g['obj'].shape
        ys, xs = np.nonzero(g['obj'] >= th_obj)           # scan order y, x
        for y, x in zip(ys, xs):
            best, best_c = 0, 0
            for k in range(tables['n_class']):
                row = tables['cv_row'].get((g['m'], g['ano'], k))
                if row is None:
                    continue
                p = np.float32(g['obj'][y, x]) * np.float32(g['cls'][k, y, x])
                if th_prob > p:
                    continue
                s = _score(tables['cv'][row], int(tables['cv_thr'][row]), p)
                if s > best:
                    best, best_c = s, k
            if best == 0:
                continue
            cands.append(dict(cx=float(g['cx'][y, x]), cy=float(g['cy'][y, x]), w=float(g['w'][y, x]),
                              h=float(g['h'][y, x]), score=best, cls=best_c, map=g['m'], anchor=g['ano']))
            if len(cands) == MAX_TMP:
                full = True
                break
    # pairwise suppression before sorting (same class, centre distance against 0.8 * mean size)
    sc = [c['score'] for c in cands]
    n = len(cands)
    for i in range(n):
        if sc[i] == 0:
            continue
        A = cands[i]
        for j in range(i + 1, n):
            if sc[j] == 0:
                continue
            B = cands[j]
            if A['cls'] != B['cls']:
                continue
            if not abs(A['cx'] - B['cx']) < 0.5 * (th_sup * A['w'] + th_sup * B['w']):
                continue
            if not abs(A['cy'] - B['cy']) < 0.5 * (th_sup * A['h'] + th_sup * B['h']):
                continue
            if sc[i] >= sc[j]:
                sc[j] = 0
            else:
                sc[i] = 0
                break
    order = sorted(range(n), key=lambda i: -sc[i])           # qsort in firmware; tie order not established
    dets = []
    for i in order:
        c = cands[i]
        s = sc[i]
        if s == 0:
            continue
        wi, hi = _round_away(c['w'] * NET_W), _round_away(c['h'] * NET_H)
        cxi, cyi = _round_away(c['cx'] * NET_W), _round_away(c['cy'] * NET_H)
        x0, y0 = cxi - int(wi / 2), cyi - int(hi / 2)
        x1, y1 = x0 + wi, y0 + hi
        cx2, cy2, w2, h2 = cxi, cyi, wi, hi
        if x1 >= 384 or x0 <= -1:
            xa, xb = max(x0, 0), (383 if x1 >= 384 else x1)
            w2 = xb - xa
            cx2 = xa + int(w2 / 2)
        if y1 >= 256 or y0 <= -1:
            ya, yb = max(y0, 0), (255 if y1 >= 256 else y1)
            h2 = yb - ya
            cy2 = ya + int(h2 / 2)
        if not (1 <= w2 <= 384 and 1 <= h2 <= 256 and 0 <= cx2 <= 383 and 0 <= cy2 <= 255 and s <= 1000):
            continue
        dets.append(dict(cx=cx2, cy=cy2, w=w2, h=h2, x0=cx2 - w2 / 2, y0=cy2 - h2 / 2, x1=cx2 + w2 / 2,
                         y1=cy2 + h2 / 2, score=s, cls=c['cls'],
                         effective=bool(s >= int(tables['eff_th'][c['cls']]))))
        if len(dets) == MAX_OUT:
            break
    return dets, cands
