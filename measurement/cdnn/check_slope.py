# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Leaky slope scan on stock weights: image-level AUC and GT recall at a fixed false-positive rate on negatives."""
import sys, numpy as np
from cdnn_model import load_asset
from cdnn_decode import load_tables, decode_raw
import coco_subset as cs
R = 'MODELS_REPO/e7_weights/neupro_s/'
kind = sys.argv[1]; N = int(sys.argv[2])
asset = R + ('qdata_animal.bin' if kind == 'animal' else 'qdata_vehicle.bin')
tab = load_tables(kind)
pos, neg = cs.select(kind, N, N)
P = [cs.load(i, kind) for i in pos]; Ng = [cs.load(i, kind) for i in neg]
xp = np.stack([d[0] for d in P]); xn = np.stack([d[0] for d in Ng])
def fwd(net, x):
    outs = [net.forward_float(x[s:s + 50]) for s in range(0, len(x), 50)]
    return [np.concatenate([o[m] for o in outs]) for m in range(2)]
for slope in [float(v) for v in sys.argv[3:]]:
    net = load_asset(asset, leaky=slope)
    op = fwd(net, xp); on = fwd(net, xn)
    sn = []
    for i in range(len(Ng)):
        raw = decode_raw([o[i] for o in on], tab, min_prob=0.02)
        sn.append(raw['prob'].max() if len(raw) else 0.0)
    sn = np.sort(np.array(sn))[::-1]
    thr = {f: float(sn[int(f * len(sn))]) for f in (0.02, 0.05, 0.1)}       # prob threshold giving that neg-image FP rate
    sp = []; gt = 0; hit = {f: 0 for f in thr}; hit_in = {f: 0 for f in thr}
    for i, d in enumerate(P):
        raw = decode_raw([o[i] for o in op], tab, min_prob=0.02)
        sp.append(raw['prob'].max() if len(raw) else 0.0)
        for g in d[1]:
            b = g['box']
            if g['crowd'] or (b[2] - b[0]) * (b[3] - b[1]) < 0.02 * 384 * 256: continue
            gt += 1
            io = np.array([cs.iou(b, [r['x0'], r['y0'], r['x1'], r['y1']]) for r in raw]) if len(raw) else np.zeros(0)
            cx = (raw['x0'] + raw['x1']) / 2; cy = (raw['y0'] + raw['y1']) / 2
            ins = (cx >= b[0]) & (cx <= b[2]) & (cy >= b[1]) & (cy <= b[3]) if len(raw) else np.zeros(0, bool)
            for f, t in thr.items():
                ok = raw['prob'] > t
                hit[f] += bool((ok & (io >= 0.5)).any()); hit_in[f] += bool((ok & ins).any())
    sp = np.array(sp); s2 = np.array(sn)
    auc = float((sp[:, None] > s2[None, :]).mean() + 0.5 * (sp[:, None] == s2[None, :]).mean())
    print('%s slope %.4f  img-AUC %.4f | GT recall IoU>=.5 at neg-img FP rate 2%%/5%%/10%%: %s | centre-inside: %s | thr %s' % (
        kind, slope, auc, ' '.join('%.3f' % (hit[f] / gt) for f in thr), ' '.join('%.3f' % (hit_in[f] / gt) for f in thr),
        ' '.join('%.2f' % t for t in thr.values())), flush=True)
