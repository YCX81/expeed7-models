# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Float32 runner vs bit-exact half-precision runner on real images.

Usage: cross_check.py <models repo> <MAIN.raw> <coco dir> <job> <n images> <out.json>
Reports, per model, how the camera-style detections differ between the two.
"""
import sys, json, time
import numpy as np, torch
import runner, exact, decode, bench

root, main_path, coco, job, n, outp = sys.argv[1:7]
n = int(n)
torch.set_num_threads(2)
J = bench.JOBS[job]
ann = json.load(open(coco + '/annotations/instances_val2017.json'))
cats = {c['name']: c['id'] for c in ann['categories']}
pos_ids = {cats[x] for x in J['pos']}
images = {i['id']: i for i in ann['images']}
ids = sorted({a['image_id'] for a in ann['annotations'] if a['category_id'] in pos_ids and a['area'] > 3000})
rng = np.random.default_rng(7)
rng.shuffle(ids)
ids = ids[:n]
T = decode.Tables(main_path, job)
c, _ = runner.load_pair(root, job)
bodies = {'stock': c['body']}
for name, fn in J['variants'].items():
    bodies[name] = runner.load_pair(root, job, fn)[1]
res = []
t0 = time.time()
for mname, body in bodies.items():
    fast = runner.Net(body, c['outputs'])
    ex = exact.ExactNet(body, c['outputs'])
    for i in ids:
        im, box = bench.load(f"{coco}/val2017/{images[i]['file_name']}")
        x = torch.from_numpy(np.asarray(im).transpose(2, 0, 1)[None].astype(np.float32) / 256)
        of = fast(x)
        oe = ex(x)
        err = max(float((a - b).abs().max()) for a, b in zip(of, oe))
        cf, _ = decode.decode(*[o[0].numpy() for o in of], T=T)
        ce, _ = decode.decode(*[o[0].numpy() for o in oe], T=T)
        res.append(dict(model=mname, img=i, max_err=err, fast=[[round(float(v), 1) for v in d] for d in cf],
                        exact=[[round(float(v), 1) for v in d] for d in ce]))
        print(job, mname, i, 'err %.3f' % err, 'n fast/exact', len(cf), len(ce),
              'top', (cf[0][4] if cf else 0), (ce[0][4] if ce else 0), '%.0fs' % (time.time() - t0), flush=True)
json.dump(res, open(outp, 'w'))
