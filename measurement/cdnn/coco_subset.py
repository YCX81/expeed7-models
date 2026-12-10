# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Pick COCO val2017 images for the sanity / overflow checks and map their boxes into the 384x256 crop."""
import json, os
import numpy as np
from PIL import Image
from cdnn_model import preprocess

COCO = 'SCRATCH/coco'
ANIMAL = ['cat', 'dog', 'horse', 'bird']
VEHICLE = ['car', 'bus', 'train', 'motorcycle', 'bicycle', 'airplane']
ALL_ANIMALS = ['bird', 'cat', 'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe', 'teddy bear']
ALL_VEHICLES = ['bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck', 'boat']
_cache = {}

def _load():
    if 'd' not in _cache:
        d = json.load(open(os.path.join(COCO, 'annotations', 'instances_val2017.json')))
        _cache['d'] = d
        _cache['cat'] = {c['id']: c['name'] for c in d['categories']}
        _cache['img'] = {i['id']: i for i in d['images']}
        by = {}
        for a in d['annotations']:
            by.setdefault(a['image_id'], []).append(a)
        _cache['ann'] = by
    return _cache

def select(kind, n_pos=200, n_neg=200, seed=0, min_frac=0.02):
    """Return (positives, negatives): lists of image ids. Positives contain at least one non-crowd target box
    covering >= min_frac of the image; negatives contain no animal (or no vehicle) category at all."""
    c = _load()
    tgt = ANIMAL if kind == 'animal' else VEHICLE
    excl = ALL_ANIMALS if kind == 'animal' else ALL_VEHICLES
    pos, neg = [], []
    for iid, im in sorted(c['img'].items()):
        anns = c['ann'].get(iid, [])
        names = {c['cat'][a['category_id']] for a in anns}
        if not (names & set(excl)):
            neg.append(iid)
        elif any(c['cat'][a['category_id']] in tgt and not a['iscrowd'] and
                 a['bbox'][2] * a['bbox'][3] >= min_frac * im['width'] * im['height'] for a in anns):
            pos.append(iid)
    rng = np.random.RandomState(seed)
    rng.shuffle(pos); rng.shuffle(neg)
    return pos[:n_pos], neg[:n_neg]

def load(iid, kind, order='RGB'):
    """Return (uint8 [3,256,384], gt list of dict(name, box=[x0,y0,x1,y1] in 384x256 px, crowd), PIL crop)."""
    c = _load()
    im = c['img'][iid]
    img = Image.open(os.path.join(COCO, 'val2017', im['file_name']))
    x, box = preprocess(img, order)
    sx, sy = 384.0 / (box[2] - box[0]), 256.0 / (box[3] - box[1])
    tgt = ANIMAL if kind == 'animal' else VEHICLE
    gts = []
    for a in c['ann'].get(iid, []):
        nm = c['cat'][a['category_id']]
        if nm not in tgt:
            continue
        bx, by, bw, bh = a['bbox']
        x0, y0, x1, y1 = (bx - box[0]) * sx, (by - box[1]) * sy, (bx + bw - box[0]) * sx, (by + bh - box[1]) * sy
        cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x1, 384), min(y1, 256)
        if cx1 - cx0 < 4 or cy1 - cy0 < 4:
            continue
        vis = (cx1 - cx0) * (cy1 - cy0) / max((x1 - x0) * (y1 - y0), 1e-6)
        gts.append(dict(name=nm, box=[cx0, cy0, cx1, cy1], crowd=bool(a['iscrowd']), vis=vis))
    return x, gts, img.convert('RGB').crop(box).resize((384, 256), Image.BILINEAR)

def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    return inter / max((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter, 1e-9)
