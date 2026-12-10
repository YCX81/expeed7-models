# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Stock vs replacement CDNN ("Auto mode") animal / vehicle detectors on COCO val2017, decoded with the DSP
postprocessor (cdnn_decode.decode_firmware).  Mirrors ../bench.py: same photo selection (seed 20261209), same
crop / resize (`load`), same label mapping (`gts_for`), same five conditions (`degrade`, noise seeded per image).

    python bench_cdnn.py animal|vehicle OUT.json [n_pos=400] [n_neg=400] [threads=2]

    python bench_cdnn.py --slope-scan          # found / clean at several leaky slopes, 150 + 150 photos, clean and dark

Environment overrides: CDNN_REPO (models checkout, read as bytes only), CDNN_COCO.

Runs stored per (image, condition, model):
  sat        integer path, saturate at the stored limits, leaky slope 0.125   <- primary
  wrap       integer path, int16 wrap-around instead of saturation
  float      float path (no clamping)
  sat_s0.1   integer saturate path at leaky slope 0.1, clean condition only (sensitivity check)

OUT.json: dict(det, eff_th, n_pos, n_neg, pos_cats, records=[dict(img, pos, cond, model, run,
          gt=[[x0,y0,x1,y1,crowd,category]], recs=[[cx,cy,w,h,score,cls,effective]])])
OUT_cells.npz (beside OUT.json): for the primary run, every output cell whose objectness logit is >= CELL_MIN,
          with all its logits, so that score_cdnn.py can re-decode with offsets added to output channels:
          key [n,7] int32 = (image id, condition index, model index, map, anchor slot, y, x), val [n,5+K] float32.
"""
import json, os, sys, time
import numpy as np, torch
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
from cdnn_model import load_asset
from cdnn_decode import load_tables, decode_firmware
from bench import load, gts_for, degrade, CONDS          # the method used for the other five detectors

REPO = os.environ.get('CDNN_REPO', 'MODELS_REPO')
COCO = os.environ.get('CDNN_COCO', 'SCRATCH/coco')
ASSETS = {
    'animal': dict(stock='e7_weights/neupro_s/qdata_animal.bin', opt='optimized_models/neupro_s/QDATA_ANI.BIN'),
    'vehicle': dict(stock='e7_weights/neupro_s/qdata_vehicle.bin', opt='optimized_models/neupro_s/QDATA_VEH.BIN'),
}
JOBS = {
    'animal': dict(pos=['cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe', 'bird'],
                   neg_excl=['cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe', 'bird']),
    'vehicle': dict(pos=['car', 'motorcycle', 'bicycle', 'bus', 'train', 'airplane'],
                    neg_excl=['car', 'motorcycle', 'bicycle', 'bus', 'train', 'airplane', 'truck', 'boat']),
}
MODELS = ['stock', 'opt']
CELL_MIN = -4.0
SLOPE, SLOPE_ALT = 0.125, 0.1


def select(det, max_pos, max_neg):
    """Same selection as bench.py main()."""
    J = JOBS[det]
    ann = json.load(open(COCO + '/annotations/instances_val2017.json'))
    cats = {c['name']: c['id'] for c in ann['categories']}
    names = {c['id']: c['name'] for c in ann['categories']}
    pos_ids = {cats[n] for n in J['pos']}
    excl_ids = {cats[n] for n in J['neg_excl']}
    by_img = {}
    for a in ann['annotations']:
        by_img.setdefault(a['image_id'], []).append(a)
    images = {i['id']: i for i in ann['images']}
    pos, neg = [], []
    for iid in sorted(images):
        cs = {a['category_id'] for a in by_img.get(iid, [])}
        if cs & pos_ids:
            pos.append(iid)
        elif not cs & excl_ids:
            neg.append(iid)
    rng = np.random.default_rng(20261209)
    rng.shuffle(pos)
    rng.shuffle(neg)
    return pos[:max_pos], neg[:max_neg], images, by_img, pos_ids, names


def prepare(iid, images, by_img, pos_ids, names):
    im, box = load(f"{COCO}/val2017/{images[iid]['file_name']}")
    g = []
    for a in by_img.get(iid, []):
        if a['category_id'] in pos_ids:
            for b in gts_for([a], box):
                g.append(b + [names[a['category_id']]])
    return im, g


def sparse_cells(outs, K):
    """outs: [map0 [N,C,H,W], map1]. Yield (n, map, slot, y, x, vals[5+K]) for cells with obj logit >= CELL_MIN."""
    keys, vals = [], []
    for m, o in enumerate(outs):
        for a in range(2):
            b = o[:, a * (5 + K):(a + 1) * (5 + K)]
            n, y, x = np.nonzero(b[:, 4] >= CELL_MIN)
            if len(n):
                keys.append(np.stack([n, np.full_like(n, m), np.full_like(n, a), y, x], 1))
                vals.append(b[n, :, y, x])
    if not keys:
        return np.zeros((0, 5), np.int64), np.zeros((0, 5 + K), np.float32)
    return np.concatenate(keys), np.concatenate(vals)


def slope_scan(n=150, slopes=(0.0, 0.0625, 0.1, 0.11, 0.125, 0.14, 0.16, 0.2, 0.25)):
    """Integer saturate path at several leaky slopes; prints found / clean (effective records, centre-inside test)."""
    inside = lambda d, g: g[0] <= d['cx'] <= g[2] and g[1] <= d['cy'] <= g[3]
    for det in ('animal', 'vehicle'):
        pos, neg, images, by_img, pos_ids, names = select(det, n, n)
        tab = load_tables(det)
        prep = [(i, p) + prepare(i, images, by_img, pos_ids, names) for i, p in [(i, 1) for i in pos] + [(i, 0) for i in neg]]
        for cond in ('clean', 'dark'):
            x = np.stack([degrade(im, cond, np.random.default_rng(i))[0].transpose(2, 0, 1) for i, p, im, g in prep]).astype(np.uint8)
            for model in MODELS:
                row = []
                for sl in slopes:
                    net = load_asset(os.path.join(REPO, ASSETS[det][model]), leaky=sl)
                    f = c = npos = 0
                    for s in range(0, len(x), 50):
                        outs = net.forward_int(x[s:s + 50], mode='saturate')[0]
                        for j in range(len(outs[0])):
                            i, p, im, g = prep[s + j]
                            E = [d for d in decode_firmware([o[j] for o in outs], tab)[0] if d['effective']]
                            S = [b for b in g if not b[4]]
                            if p and S:
                                npos += 1
                                f += any(inside(d, b) for d in E for b in S)
                            elif not p:
                                c += not E
                    row.append('%.4g: %.0f/%.0f' % (sl, 100 * f / npos, 100 * c / len(neg)))
                print(det, cond, model, 'slope: found/clean ', '  '.join(row), flush=True)


def main():
    if sys.argv[1] == '--slope-scan':
        torch.set_num_threads(2)
        return slope_scan()
    det, outp = sys.argv[1:3]
    max_pos = int(sys.argv[3]) if len(sys.argv) > 3 else 400
    max_neg = int(sys.argv[4]) if len(sys.argv) > 4 else 400
    torch.set_num_threads(int(sys.argv[5]) if len(sys.argv) > 5 else 2)
    pos, neg, images, by_img, pos_ids, names = select(det, max_pos, max_neg)
    tab = load_tables(det)
    K = tab['n_class']
    nets = {m: load_asset(os.path.join(REPO, ASSETS[det][m]), leaky=SLOPE) for m in MODELS}
    nets_alt = {m: load_asset(os.path.join(REPO, ASSETS[det][m]), leaky=SLOPE_ALT) for m in MODELS}
    records, ckeys, cvals = [], [], []
    tsec = dict(sat=0.0, wrap=0.0, float=0.0, decode=0.0)
    t0 = time.time()
    items = [(i, 1) for i in pos] + [(i, 0) for i in neg]
    B = 16
    for s in range(0, len(items), B):
        chunk = items[s:s + B]
        prepared = [(iid, is_pos) + prepare(iid, images, by_img, pos_ids, names) for iid, is_pos in chunk]
        for ci, cond in enumerate(CONDS):
            xs, meta = [], []
            for iid, is_pos, im, g in prepared:
                arr, sc, (ox, oy) = degrade(im, cond, np.random.default_rng(iid))
                xs.append(arr.transpose(2, 0, 1))
                meta.append([[round(b[0] * sc + ox, 1), round(b[1] * sc + oy, 1), round(b[2] * sc + ox, 1),
                              round(b[3] * sc + oy, 1), b[4], b[5]] for b in g])
            x = np.ascontiguousarray(np.stack(xs)).astype(np.uint8)
            for mi, mname in enumerate(MODELS):
                runs = {}
                t = time.time(); runs['sat'] = nets[mname].forward_int(x, mode='saturate')[0]; tsec['sat'] += time.time() - t
                t = time.time(); runs['wrap'] = nets[mname].forward_int(x, mode='wrap')[0]; tsec['wrap'] += time.time() - t
                t = time.time(); runs['float'] = nets[mname].forward_float(x); tsec['float'] += time.time() - t
                if cond == 'clean':
                    runs['sat_s0.1'] = nets_alt[mname].forward_int(x, mode='saturate')[0]
                k5, v = sparse_cells(runs['sat'], K)
                if len(k5):
                    iid_col = np.array([prepared[n][0] for n in k5[:, 0]])
                    ckeys.append(np.stack([iid_col, np.full(len(k5), ci), np.full(len(k5), mi),
                                           k5[:, 1], k5[:, 2], k5[:, 3], k5[:, 4]], 1).astype(np.int32))
                    cvals.append(v.astype(np.float32))
                t = time.time()
                for run, outs in runs.items():
                    for k, (iid, is_pos, im, g) in enumerate(prepared):
                        dets, _ = decode_firmware([o[k] for o in outs], tab)
                        records.append(dict(img=iid, pos=is_pos, cond=cond, model=mname, run=run, gt=meta[k],
                                            recs=[[d['cx'], d['cy'], d['w'], d['h'], d['score'], d['cls'],
                                                   int(d['effective'])] for d in dets]))
                tsec['decode'] += time.time() - t
        if s % 80 == 0:
            print(det, s, len(items), '%.0fs' % (time.time() - t0), {k: round(v) for k, v in tsec.items()}, flush=True)
    json.dump(dict(det=det, eff_th=[int(v) for v in tab['eff_th']], n_pos=len(pos), n_neg=len(neg),
                   pos_cats=JOBS[det]['pos'], conds=CONDS, models=MODELS, slope=SLOPE, slope_alt=SLOPE_ALT,
                   cell_min=CELL_MIN, seconds=dict(total=time.time() - t0, **tsec), records=records), open(outp, 'w'))
    np.savez_compressed(outp[:-5] + '_cells.npz', key=np.concatenate(ckeys), val=np.concatenate(cvals))
    print(det, 'done', '%.0fs' % (time.time() - t0), tsec)


if __name__ == '__main__':
    main()
