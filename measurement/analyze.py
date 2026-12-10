# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Score bench.py output.

A detection counts as on-subject when its centre lies inside an annotated box of
the target categories (the detectors emit part boxes such as torso, head, face
and eye, so box overlap with a whole-subject annotation is the wrong test; for
autofocus the question is whether the point lands on the subject).

Two operating points per detection, in the camera's own score units (rank 0..1000):
  emit : everything the accelerator-side consumer outputs (rank >= about 300)
  conf : rank >= the second per-class threshold stored beside the curves
         (941/801 for birds, 981 vehicles/airplanes, 800 people); which threshold
         the host applies in which state is not fully traced.
AP is threshold-free: all gated candidates ranked by raw probability over all
images, one true positive per annotated subject, further hits on a found subject
ignored, off-subject candidates false.

Usage: analyze.py <bench json> [...]
"""
import sys, json
from collections import defaultdict
import numpy as np


def inside(d, g):
    return g[0] <= d[0] <= g[2] and g[1] <= d[1] <= g[3]


def size_class(g):
    m = max(g[2] - g[0], g[3] - g[1])
    return 'small' if m < 64 else ('medium' if m < 160 else 'large')


def ap_pointing(recs):
    cands, ngt = [], 0
    for ri, r in enumerate(recs):
        gts = [g for g in r['gt'] if not g[4]]
        ngt += len(gts)
        for d in r['raw']:
            cands.append((d[4], ri, d))
    cands.sort(key=lambda z: -z[0])
    found = set()
    tp = fp = 0
    precs = []
    for p, ri, d in cands:
        r = recs[ri]
        hit = None
        any_in = False
        for gi, g in enumerate(r['gt']):
            if inside(d, g):
                any_in = True
                if not g[4] and (ri, gi) not in found and hit is None:
                    hit = gi
        if hit is not None:
            found.add((ri, hit))
            tp += 1
            precs.append(tp / (tp + fp))
        elif not any_in:
            fp += 1
    return sum(precs) / ngt if ngt else float('nan'), ngt


def summarize(path):
    d = json.load(open(path))
    thr = d['tables']['thr']
    job = d['job']
    groups = defaultdict(list)
    for r in d['records']:
        groups[(r['cond'], r['model'])].append(r)
    rows = []
    for (cond, model), recs in groups.items():
        pos = [r for r in recs if r['pos'] and any(not g[4] for g in r['gt'])]
        neg = [r for r in recs if not r['pos']]
        out = dict(job=job, cond=cond, model=model, n_pos=len(pos), n_neg=len(neg))
        for op in ('emit', 'conf'):
            def keep(dd):
                return op == 'emit' or dd[4] >= thr[min(dd[5], len(thr) - 1)] if job != '754' else (op == 'emit' or dd[4] >= thr[0])
            img_found = 0
            gt_tot = defaultdict(int)
            gt_hit = defaultdict(int)
            off = 0
            for r in pos:
                dets = [x for x in r['cam'] if keep(x)]
                f = False
                for g in r['gt']:
                    if g[4]:
                        continue
                    sc = size_class(g)
                    gt_tot[sc] += 1
                    if any(inside(x, g) for x in dets):
                        gt_hit[sc] += 1
                        f = True
                img_found += f
                off += sum(1 for x in dets if not any(inside(x, g) for g in r['gt']))
            out[op + '_img_found'] = img_found / max(len(pos), 1)
            for sc in ('small', 'medium', 'large'):
                out[op + '_recall_' + sc] = gt_hit[sc] / gt_tot[sc] if gt_tot[sc] else float('nan')
                out['n_gt_' + sc] = gt_tot[sc]
            out[op + '_off_per_img'] = off / max(len(pos), 1)
            nd = [sum(1 for x in r['cam'] if keep(x)) for r in neg]
            out[op + '_neg_clean'] = sum(1 for n in nd if n == 0) / max(len(neg), 1)
            out[op + '_neg_per_img'] = sum(nd) / max(len(neg), 1)
        out['ap'], _ = ap_pointing(pos + neg)
        top = [max([x[4] for x in r['cam']], default=0) for r in pos]
        out['median_top_rank'] = float(np.median(top)) if top else 0
        rows.append(out)
    return d['tables'], rows


CONDS = ['clean', 'noise', 'dark', 'blur', 'small']
if __name__ == '__main__':
    allrows = []
    for p in sys.argv[1:]:
        tables, rows = summarize(p)
        allrows += rows
        job = rows[0]['job']
        print(f"\n## {job}  (pos {rows[0]['n_pos']}, neg {rows[0]['n_neg']}; thresholds {tables['thr']}; subjects small/medium/large "
              f"{rows[0]['n_gt_small']}/{rows[0]['n_gt_medium']}/{rows[0]['n_gt_large']} in clean)")
        print('| cond | model | AP | found emit | found conf | recall S/M/L conf | off-subj/img emit | neg clean emit | neg clean conf | median top rank |')
        print('|---|---|---|---|---|---|---|---|---|---|')
        models = sorted({r['model'] for r in rows}, key=lambda m: (m != 'stock', m))
        for c in CONDS:
            for m in models:
                r = [x for x in rows if x['cond'] == c and x['model'] == m][0]
                print(f"| {c} | {m} | {r['ap']:.3f} | {r['emit_img_found']:.1%} | {r['conf_img_found']:.1%} | "
                      f"{r['conf_recall_small']:.0%}/{r['conf_recall_medium']:.0%}/{r['conf_recall_large']:.0%} | {r['emit_off_per_img']:.2f} | "
                      f"{r['emit_neg_clean']:.1%} | {r['conf_neg_clean']:.1%} | {r['median_top_rank']:.0f} |")
    json.dump(allrows, open('summary.json', 'w'), indent=1)
