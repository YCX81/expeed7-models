# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""744 stock vs replacements on the CUB-200-2011 test split (boxes + eye points).
Usage: bench_cub.py <models repo> <MAIN.raw> <CUB_200_2011 dir> <out.json> [n] [threads]"""
import sys, json, time
import numpy as np, torch
import os
import runner, decode, bench

root, main_path, cub, outp = sys.argv[1:5]
n = int(sys.argv[5]) if len(sys.argv) > 5 else 400
torch.set_num_threads(int(sys.argv[6]) if len(sys.argv) > 6 else 4)
names = dict(l.split() for l in open(cub + '/images.txt'))
split = dict(l.split() for l in open(cub + '/train_test_split.txt'))
boxes = {l.split()[0]: [float(v) for v in l.split()[1:]] for l in open(cub + '/bounding_boxes.txt')}
eyes = {}
for l in open(cub + '/parts/part_locs.txt'):
    i, p, x, y, v = l.split()
    if p in ('7', '11') and v == '1':
        eyes.setdefault(i, []).append((float(x), float(y)))
ids = [i for i in names if split[i] == '0']
rng = np.random.default_rng(20261209); rng.shuffle(ids); ids = ids[:n]
T = decode.Tables(main_path, '744')
c, _ = runner.load_pair(root, '744')
nets = {'stock': runner.Net(c['body'], c['outputs'])}
variants = json.loads(os.environ['E7_VARIANTS']) if os.environ.get('E7_VARIANTS') else bench.JOBS['744']['variants']
for name, fn in variants.items():
    nets[name] = runner.Net(runner.load_pair(root, '744', fn)[1], c['outputs'])
records = []; t0 = time.time(); B = 8
for s in range(0, len(ids), B):
    prepared = []
    for i in ids[s:s + B]:
        im, box = bench.load(f"{cub}/images/{names[i]}")
        g = bench.gts_for([dict(bbox=boxes[i])], box)
        sc = 384.0 / (box[2] - box[0])
        e = [((x - box[0]) * sc, (y - box[1]) * sc) for x, y in eyes.get(i, [])]
        e = [p for p in e if 0 <= p[0] < 384 and 0 <= p[1] < 256]
        prepared.append((i, im, g, e))
    for cond in bench.CONDS:
        xs, meta = [], []
        for i, im, g, e in prepared:
            arr, sc, (ox, oy) = bench.degrade(im, cond, np.random.default_rng(int(i)))
            xs.append(arr.transpose(2, 0, 1))
            meta.append(([[b[0] * sc + ox, b[1] * sc + oy, b[2] * sc + ox, b[3] * sc + oy, 0] for b in g], [[p[0] * sc + ox, p[1] * sc + oy] for p in e]))
        x = torch.from_numpy(np.stack(xs).astype(np.float32) / 256)
        for mname, net in nets.items():
            outs = net(x)
            for k, (i, im, g, e) in enumerate(prepared):
                cam, raw = decode.decode(*[o[k].numpy() for o in outs], T=T)
                records.append(dict(img=int(i), pos=1, cond=cond, model=mname, gt=[[round(v, 1) for v in b] for b in meta[k][0]],
                                    eyes=[[round(v, 1) for v in p] for p in meta[k][1]],
                                    cam=[[round(float(v), 1) for v in d[:4]] + [int(d[4]), int(d[5])] for d in cam],
                                    raw=[[round(float(v), 1) for v in d[:4]] + [round(float(d[4]), 4), int(d[5])] for d in raw]))
    if s % 80 == 0: print('cub', s, len(ids), '%.0fs' % (time.time() - t0), flush=True)
json.dump(dict(job='744', tables=T.describe(), records=records), open(outp, 'w'))
print('done')
