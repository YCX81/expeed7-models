# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Quick evaluation harness for tuning experiments.

Loads a fixed subset of the test photos once (from the records of an earlier
bench run), runs any model body over them, and reports a compact set of numbers.
Heads are returned so calibration can be searched without re-running the network.
"""
import json, os
import numpy as np, torch
import runner, decode, bench, analyze, pcnn, host

COCO = os.environ.get('E7_COCO', '')
CUB = os.environ.get('E7_CUB', '')
OUT = os.environ.get('E7_OUT', '')
ROOT = os.environ.get('E7_MODELS', '')
MAIN = os.environ.get('E7_MAIN', '')


def near_eye(x, r):
    g = r['gt'][0]
    tol = max(4.0, 0.06 * max(g[2] - g[0], g[3] - g[1]))
    return any((x[0] - e[0]) ** 2 + (x[1] - e[1]) ** 2 <= tol * tol for e in r.get('eyes', []))


class Set:
    """A list of (record, uint8 CHW image)."""

    def __init__(self, job, conds=('clean', 'dark'), n_pos=200, n_neg=200, cub_n=0, cub_conds=('clean', 'dark', 'small')):
        self.job = job
        self.T = decode.Tables(MAIN, job)
        self.items = []
        ann = json.load(open(COCO + '/annotations/instances_val2017.json'))
        images = {i['id']: i for i in ann['images']}
        d = json.load(open(f'{OUT}/bench_{job}.json'))
        seen = {}
        for r in d['records']:
            if r['model'] == 'stock':
                seen[(r['img'], r['cond'])] = r
        pos = sorted({k[0] for k, r in seen.items() if r['pos'] and any(not g[4] for g in r['gt'])})[:n_pos]
        neg = sorted({k[0] for k, r in seen.items() if not r['pos']})[:n_neg]
        for img in pos + neg:
            im, _ = bench.load(f"{COCO}/val2017/{images[img]['file_name']}")
            for cond in conds:
                r = seen[(img, cond)]
                arr, _, _ = bench.degrade(im, cond, np.random.default_rng(img))
                self.items.append((dict(set='everyday', cond=cond, pos=r['pos'], gt=r['gt'], img=img), arr.transpose(2, 0, 1).copy()))
        if cub_n:
            names = dict(l.split() for l in open(CUB + '/images.txt'))
            d = json.load(open(f'{OUT}/cub_744.json'))
            seen = {}
            for r in d['records']:
                if r['model'] == 'stock' and r['gt']:
                    seen[(r['img'], r['cond'])] = r
            for img in sorted({k[0] for k in seen})[:cub_n]:
                im, _ = bench.load(f"{CUB}/images/{names[str(img)]}")
                for cond in cub_conds:
                    r = seen[(img, cond)]
                    arr, _, _ = bench.degrade(im, cond, np.random.default_rng(img))
                    self.items.append((dict(set='birds', cond=cond, pos=1, gt=r['gt'], eyes=r['eyes'], img=img), arr.transpose(2, 0, 1).copy()))
        c, _ = runner.load_pair(ROOT, job)
        self.container = c
        self.stock_body = c['body']

    def heads(self, body, batch=8):
        net = runner.Net(body, self.container['outputs'])
        out = []
        for s in range(0, len(self.items), batch):
            x = torch.from_numpy(np.stack([a for _, a in self.items[s:s + batch]]).astype(np.float32) / 256)
            outs = net(x)
            for k in range(len(x)):
                out.append([o[k].numpy().copy() for o in outs])
        return out

    def score(self, heads, transform=None, thr=None):
        """Decode heads (optionally transformed) and compute metrics."""
        T = self.T
        conf = lambda x: host.admitted(self.job, x, thr or 'search')
        acc = {}

        def add(k, v):
            acc.setdefault(k, []).append(v)
        for (r, _), h in zip(self.items, heads):
            if transform:
                h = transform([a.copy() for a in h])
            cam = decode.decode(*h, T=T)[0]
            key = f"{r['set']}/{r['cond']}"
            if r['pos']:
                gts = [g for g in r['gt'] if not g[4]]
                add(key + ' found', any(conf(x) and any(analyze.inside(x, g) for g in gts) for x in cam))
                add(key + ' found-any', any(any(analyze.inside(x, g) for g in gts) for x in cam))
                if r['set'] == 'birds' and r.get('eyes'):
                    add(key + ' eye', any(conf(x) and x[5] in (2, 3) and near_eye(x, r) for x in cam))
            else:
                add(key + ' no-subject clean', not any(conf(x) for x in cam))
                add(key + ' no-subject clean-any', not cam)
        return {k: float(np.mean(v)) for k, v in acc.items()}


def weight_spans(body):
    """Byte spans of weights and biases in a model body."""
    ev, _, _ = pcnn.parse(body)
    spans = []
    for p, kind, v in ev:
        if kind == 'matrix':
            b = v['block']
            spans.append((v['batch'], int(b['data_body_offset'], 16), 512 + (32 if b['bias_body_offset'] else 0)))
    return spans


def blend(a, b, alpha, batches=None):
    """alpha*a + (1-alpha)*b on weights and biases (optionally only in the given batches)."""
    out = bytearray(b)
    for batch, off, n in weight_spans(a):
        if batches is not None and batch not in batches:
            continue
        wa = np.frombuffer(a, '<f2', n // 2, off).astype(np.float64)
        wb = np.frombuffer(b, '<f2', n // 2, off).astype(np.float64)
        out[off:off + n] = (alpha * wa + (1 - alpha) * wb).astype('<f2').tobytes()
    return bytes(out)


def fmt(m, keys=None):
    keys = keys or sorted(m)
    return '  '.join('%s %.0f' % (k, 100 * m[k]) for k in keys if k in m)
