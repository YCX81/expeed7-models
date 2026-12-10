# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Evidence script: detection quality of STOCK weights under alternative conventions (stride-2 padding side, kernel
transpose / flip, leaky slope, input order / scale).  python check_conventions.py animal|vehicle N [key=value ...] pad|orient|leaky|slope|input"""
import sys
import numpy as np, torch
import torch.nn.functional as F
from cdnn_model import load_asset
from cdnn_decode import load_tables, decode_raw
import coco_subset as cs
R = 'MODELS_REPO/e7_weights/neupro_s/'
kind = sys.argv[1]; N = int(sys.argv[2]); which = sys.argv[3:]
asset = R + ('qdata_animal.bin' if kind == 'animal' else 'qdata_vehicle.bin')
tab = load_tables(kind)
pos, neg = cs.select(kind, N, N)
data = {}
for order in ('RGB', 'BGR'):
    data[order] = ([cs.load(i, kind, order) for i in pos], [cs.load(i, kind, order) for i in neg])

def run(net, x, opt):
    x = torch.as_tensor(x).float() * opt.get('in_scale', 1 / 256) + opt.get('in_off', 0.0)
    acts = {0: x}
    for L in net.layers[1:]:
        a = acts[L.inputs[0]]
        if L.kind == 'conv':
            W = L.Wf
            if L.k == 3:
                tr = opt.get('s2_tr', 0) if L.stride == 2 else opt.get('s1_tr', 0)
                fl = opt.get('s2_fl', 0) if L.stride == 2 else opt.get('s1_fl', 0)
                if tr: W = W.transpose(2, 3)
                if fl & 1: W = W.flip(2)
                if fl & 2: W = W.flip(3)
            if L.stride == 2 and opt.get('s2_pad', 'sym') != 'sym':
                p = (0, 1, 0, 1) if opt['s2_pad'] == 'br' else (1, 0, 1, 0)
                # 'br': taps at 2y..2y+2 ; 'tl' handled as sym shifted
                y = F.conv2d(F.pad(a, p), W, L.bf, stride=2) if opt['s2_pad'] == 'br' else F.conv2d(F.pad(a, (2, 0, 2, 0)), W, L.bf, stride=2)
            else:
                y = F.conv2d(a, W, L.bf, stride=L.stride, padding=L.pad)
            if L.act == 2: y = F.leaky_relu(y, opt.get('leaky', 0.125))
            if L.pool: y = F.max_pool2d(y, L.pool, L.pool)
        elif L.kind == 'maxpool': y = F.max_pool2d(a, 2, 2)
        else: y = a
        acts[L.index] = y
    return [acts[i].numpy() for i in net.outputs]

def evaluate(opt):
    net = load_asset(asset)
    P, Ng = data[opt.get('order', 'RGB')]
    xp = np.stack([d[0] for d in P]); xn = np.stack([d[0] for d in Ng])
    with torch.no_grad():
        op = run(net, xp, opt); on = run(net, xn, opt)
    hit = tot = 0; sp = []; sn = []; ious = []; offs = []
    for i, d in enumerate(P):
        raw = decode_raw([o[i] for o in op], tab, min_prob=0.05)
        sp.append(raw['prob'].max() if len(raw) else 0.0)
        r3 = raw[raw['prob'] >= 0.3]
        for g in d[1]:
            b = g['box']
            if g['crowd'] or (b[2] - b[0]) * (b[3] - b[1]) < 0.02 * 384 * 256: continue
            tot += 1
            io = [cs.iou(b, [r['x0'], r['y0'], r['x1'], r['y1']]) for r in r3]
            hit += any(v >= 0.5 for v in io)
            if len(io): ious.append(max(io))
            if len(io) and max(io) >= 0.4:
                r = r3[int(np.argmax(io))]
                offs.append(((r['x0'] + r['x1'] - b[0] - b[2]) / 2, (r['y0'] + r['y1'] - b[1] - b[3]) / 2, max(io)))
    for i in range(len(Ng)):
        raw = decode_raw([o[i] for o in on], tab, min_prob=0.05)
        sn.append(raw['prob'].max() if len(raw) else 0.0)
    sp, sn = np.array(sp), np.array(sn)
    auc = float((sp[:, None] > sn[None, :]).mean() + 0.5 * (sp[:, None] == sn[None, :]).mean())
    offs = np.array(offs) if offs else np.zeros((1, 3))
    return 'recall@.5(p>=.3) %2d/%d=%.3f  meanBestIoU %.3f  img-AUC %.3f  neg imgs p>=.3: %.2f p>=.5: %.2f | matched n=%d dx %+.1f dy %+.1f (se %.1f) IoU %.3f' % (
        hit, tot, hit / tot, np.mean(ious) if ious else 0, auc, (sn >= 0.3).mean(), (sn >= 0.5).mean(), len(offs), offs[:, 0].mean(), offs[:, 1].mean(), offs[:, :2].std() / np.sqrt(len(offs)), offs[:, 2].mean())

base = {}
grids = {
 'leaky': [dict(leaky=v) for v in (0.05, 0.1, 0.125, 0.15, 0.175, 0.2)],
 'orient': [dict(s1_tr=a, s2_tr=b) for a in (0, 1) for b in (0, 1)] + [dict(s1_fl=3), dict(s2_fl=3), dict(s1_fl=3, s2_fl=3), dict(s1_fl=1), dict(s1_fl=2)],
 'pad': [dict(s2_pad=v) for v in ('sym', 'br', 'tl')],
 'slope': [dict(leaky=v) for v in (0.09, 0.1, 0.11, 0.125)],
 'input': [dict(order='BGR'), dict(in_scale=1 / 255), dict(in_off=-0.5), dict(in_scale=1 / 128, in_off=-1.0), dict(in_scale=1 / 512)],
}
for kv in [w for w in which if '=' in w]:
    k, v = kv.split('='); base[k] = float(v) if '.' in v else (int(v) if v.isdigit() else v)
print('base', base, evaluate(base), flush=True)
for w in which:
    if w in grids:
        for o in grids[w]:
            oo = dict(base); oo.update(o)
            print('%-28s' % o, evaluate(oo), flush=True)
