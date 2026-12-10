# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Stock vs replacement PCNN detectors on COCO val2017, decoded the camera's way.

Usage: bench.py <models repo> <Z6III C2.01 MAIN.raw> <coco dir> <job> <out.json> [max_pos] [max_neg]

Images are centre-cropped to 3:2 and resized to 384x256 RGB (assumed input form;
the camera's own preparation of this image is not traced). Conditions:
  clean   as is
  noise   high-ISO style noise at normal brightness
  dark    3 stops under plus noise
  blur    Gaussian blur, sigma 2.5 px
  small   whole frame shrunk to 1/3 on a flat canvas (subjects one third the size)
"""
import sys, json, time
import numpy as np, torch
from PIL import Image, ImageFilter
import os
import runner, decode

JOBS = {
    '744': dict(pos=['bird'], neg_excl=['bird'], variants={'opt_v3': 'PCNNP744_V3.BIN', 'opt_v2': 'PCNNP744_V2.BIN'}),
    '740': dict(pos=['cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe'],
                neg_excl=['bird', 'cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe'],
                variants={'opt': 'PCNNP740.BIN'}),
    '750': dict(pos=['car', 'motorcycle', 'bicycle', 'bus', 'train'],
                neg_excl=['car', 'motorcycle', 'bicycle', 'bus', 'train', 'truck', 'airplane', 'boat'],
                variants={'opt': 'PCNNP750.BIN'}),
    '754': dict(pos=['airplane'], neg_excl=['airplane'], variants={'opt': 'PCNNP754.BIN'}),
    '700': dict(pos=['person'], neg_excl=['person'], variants={'opt': 'PCNNP700.BIN'}),
}
CONDS = ['clean', 'noise', 'dark', 'blur', 'small']


def crop_box(w, h):
    if w * 2 > h * 3:
        nw = h * 3 // 2
        return ((w - nw) // 2, 0, (w - nw) // 2 + nw, h)
    nh = w * 2 // 3
    return (0, (h - nh) // 2, w, (h - nh) // 2 + nh)


def load(path):
    im = Image.open(path).convert('RGB')
    box = crop_box(*im.size)
    return im.crop(box).resize((384, 256), Image.BILINEAR), box


def gts_for(anns, box):
    """GT boxes [x0,y0,x1,y1] in 384x256 coordinates, clipped to the crop."""
    sc = 384.0 / (box[2] - box[0])
    out = []
    for a in anns:
        x, y, w, h = a['bbox']
        x0, y0, x1, y1 = (x - box[0]) * sc, (y - box[1]) * sc, (x + w - box[0]) * sc, (y + h - box[1]) * sc
        cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x1, 384), min(y1, 256)
        if cx1 <= cx0 or cy1 <= cy0:
            continue
        if (cx1 - cx0) * (cy1 - cy0) < 0.5 * (x1 - x0) * (y1 - y0):
            continue
        out.append([cx0, cy0, cx1, cy1, int(a.get('iscrowd', 0))])
    return out


def degrade(im, cond, rng):
    if cond == 'clean':
        return np.asarray(im), 1.0, (0, 0)
    if cond == 'blur':
        return np.asarray(im.filter(ImageFilter.GaussianBlur(2.5))), 1.0, (0, 0)
    if cond == 'small':
        a = np.asarray(im)
        canvas = np.empty_like(a)
        canvas[:] = a.reshape(-1, 3).mean(0).astype(np.uint8)
        s = im.resize((128, 85), Image.BILINEAR)
        canvas[85:170, 128:256] = np.asarray(s)
        return canvas, 1 / 3.0, (128, 85)
    lin = (np.asarray(im).astype(np.float64) / 255) ** 2.2
    if cond == 'noise':
        sig = np.sqrt(0.02 * lin + 0.0008)
        out = lin + rng.normal(size=lin.shape) * sig
    elif cond == 'dark':
        d = lin / 8
        sig = np.sqrt(0.004 * d + 0.0001)
        out = d + rng.normal(size=lin.shape) * sig
    out = np.clip(out, 0, 1) ** (1 / 2.2)
    return (out * 255 + 0.5).astype(np.uint8), 1.0, (0, 0)


def main():
    root, main_path, coco, job, outp = sys.argv[1:6]
    max_pos = int(sys.argv[6]) if len(sys.argv) > 6 else 300
    max_neg = int(sys.argv[7]) if len(sys.argv) > 7 else 300
    torch.set_num_threads(int(sys.argv[8]) if len(sys.argv) > 8 else 4)
    J = JOBS[job]
    ann = json.load(open(coco + '/annotations/instances_val2017.json'))
    cats = {c['name']: c['id'] for c in ann['categories']}
    pos_ids = {cats[n] for n in J['pos']}
    excl_ids = {cats[n] for n in J['neg_excl']}
    by_img = {}
    for a in ann['annotations']:
        by_img.setdefault(a['image_id'], []).append(a)
    images = {i['id']: i for i in ann['images']}
    pos, neg = [], []
    for iid in sorted(images):
        aa = by_img.get(iid, [])
        cs = {a['category_id'] for a in aa}
        if cs & pos_ids:
            pos.append(iid)
        elif not cs & excl_ids:
            neg.append(iid)
    rng = np.random.default_rng(20261209)
    rng.shuffle(pos)
    rng.shuffle(neg)
    pos, neg = pos[:max_pos], neg[:max_neg]
    T = decode.Tables(main_path, job)
    c, _ = runner.load_pair(root, job)
    nets = {'stock': runner.Net(c['body'], c['outputs'])}
    variants = json.loads(os.environ['E7_VARIANTS']) if os.environ.get('E7_VARIANTS') else J['variants']
    for name, fn in variants.items():
        nets[name] = runner.Net(runner.load_pair(root, job, fn)[1], c['outputs'])
    records = []
    t0 = time.time()
    items = [(i, 1) for i in pos] + [(i, 0) for i in neg]
    B = 8
    for s in range(0, len(items), B):
        chunk = items[s:s + B]
        prepared = []
        for iid, is_pos in chunk:
            im, box = load(f"{coco}/val2017/{images[iid]['file_name']}")
            g = gts_for([a for a in by_img.get(iid, []) if a['category_id'] in pos_ids], box)
            prepared.append((iid, is_pos, im, g))
        for cond in CONDS:
            xs, meta = [], []
            for iid, is_pos, im, g in prepared:
                r = np.random.default_rng(iid)
                arr, sc, (ox, oy) = degrade(im, cond, r)
                xs.append(arr.transpose(2, 0, 1))
                meta.append([[b[0] * sc + ox, b[1] * sc + oy, b[2] * sc + ox, b[3] * sc + oy, b[4]] for b in g])
            x = torch.from_numpy(np.stack(xs).astype(np.float32) / 256)
            for mname, net in nets.items():
                outs = net(x)
                for k, (iid, is_pos, im, g) in enumerate(prepared):
                    cam, raw = decode.decode(*[o[k].numpy() for o in outs], T=T)
                    records.append(dict(img=iid, pos=is_pos, cond=cond, model=mname, gt=[[round(v, 1) for v in b] for b in meta[k]],
                                        cam=[[round(float(v), 1) for v in d[:4]] + [int(d[4]), int(d[5])] for d in cam],
                                        raw=[[round(float(v), 1) for v in d[:4]] + [round(float(d[4]), 4), int(d[5])] for d in raw]))
        if s % 80 == 0:
            print(job, s, len(items), '%.0fs' % (time.time() - t0), flush=True)
    json.dump(dict(job=job, tables=T.describe(), n_pos=len(pos), n_neg=len(neg), records=records), open(outp, 'w'))
    print(job, 'done', '%.0fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
