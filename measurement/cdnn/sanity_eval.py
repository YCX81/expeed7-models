# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Sanity check of the CDNN runner on COCO val2017 (stock or replacement asset).

    python sanity_eval.py animal|vehicle ASSET [N=200] [order=RGB] [--png]

Positives: images with a cat/dog/horse/bird (animal) or car/bus/train/motorcycle/bicycle/airplane (vehicle) box
covering >= 2 % of the frame.  Negatives: images without any animal (vehicle) category.  Images are centre-cropped
to 3:2 and resized to 384x256.  Detections are whole objects *and parts* (heads, eyes ...), so two measures are
given: IoU >= 0.5 against the COCO box (whole-object classes only can satisfy it) and "centre inside a GT box".
"""
import os, sys
import numpy as np
from cdnn_model import load_asset
from cdnn_decode import load_tables, decode_raw, decode_firmware
import coco_subset as cs

def main():
    kind, asset = sys.argv[1], sys.argv[2]
    args = [a for a in sys.argv[3:] if not a.startswith('--')]
    N = int(args[0]) if args else 200
    order = args[1] if len(args) > 1 else 'RGB'
    png = '--png' in sys.argv
    net = load_asset(asset); tab = load_tables(kind)
    pos, neg = cs.select(kind, N, N)
    K = tab['n_class']
    res = dict(gt=0, gt_iou=0, gt_iou_fw=0, gt_in=0, fw_pos=0, fw_pos_in=0, fw_pos_eff=0, fw_neg=0, fw_neg_eff=0,
               neg_img_any=0, neg_img_eff=0, cover=[], cls_pos=np.zeros(K, int), cls_neg=np.zeros(K, int))
    names = cs.ANIMAL if kind == 'animal' else cs.VEHICLE
    cls_cat = np.zeros((K, len(names)), int)
    sp, sn = [], []
    shown = 0
    for group, ids in (('pos', pos), ('neg', neg)):
        for s in range(0, len(ids), 32):
            batch = [cs.load(i, kind, order) for i in ids[s:s + 32]]
            outs = net.forward_float(np.stack([b[0] for b in batch]))
            for j, (x, gts, im) in enumerate(batch):
                o = [a[j] for a in outs]
                raw = decode_raw(o, tab, min_prob=0.05)
                dets, _ = decode_firmware(o, tab)
                best = float(raw['prob'].max()) if len(raw) else 0.0
                if group == 'neg':
                    sn.append(best)
                    res['fw_neg'] += len(dets); res['fw_neg_eff'] += sum(d['effective'] for d in dets)
                    res['neg_img_any'] += bool(dets); res['neg_img_eff'] += any(d['effective'] for d in dets)
                    for d in dets: res['cls_neg'][d['cls']] += 1
                    continue
                sp.append(best)
                m = np.zeros((256, 384), bool)
                for g in gts:
                    b = [int(v) for v in g['box']]; m[b[1]:b[3], b[0]:b[2]] = True
                res['cover'].append(m.mean())
                r5 = raw[raw['prob'] >= 0.5]
                for g in gts:
                    b = g['box']
                    if g['crowd'] or (b[2] - b[0]) * (b[3] - b[1]) < 0.02 * 384 * 256: continue
                    res['gt'] += 1
                    res['gt_iou'] += any(cs.iou(b, [r['x0'], r['y0'], r['x1'], r['y1']]) >= 0.5 for r in r5)
                    res['gt_iou_fw'] += any(cs.iou(b, [d['x0'], d['y0'], d['x1'], d['y1']]) >= 0.5 for d in dets)
                    res['gt_in'] += any(b[0] <= d['cx'] <= b[2] and b[1] <= d['cy'] <= b[3] for d in dets)
                for d in dets:
                    res['fw_pos'] += 1; res['fw_pos_eff'] += d['effective']; res['cls_pos'][d['cls']] += 1
                    inside = [g for g in gts if g['box'][0] <= d['cx'] <= g['box'][2] and g['box'][1] <= d['cy'] <= g['box'][3]]
                    res['fw_pos_in'] += bool(inside)
                    if inside:
                        g = min(inside, key=lambda g: (g['box'][2] - g['box'][0]) * (g['box'][3] - g['box'][1]))
                        cls_cat[d['cls'], names.index(g['name'])] += 1
                if png and shown < 4 and dets and s == 0 and j % 3 == 0:
                    from PIL import ImageDraw
                    im = im.resize((768, 512)); dr = ImageDraw.Draw(im)
                    for g in gts:
                        dr.rectangle([2 * v for v in g['box']], outline=(0, 255, 0), width=2)
                    for d in dets:
                        col = (255, 0, 0) if d['effective'] else (255, 200, 0)
                        dr.rectangle([2 * d['x0'], 2 * d['y0'], 2 * d['x1'], 2 * d['y1']], outline=col, width=2)
                        dr.text((2 * d['x0'] + 3, 2 * d['y0'] + 2), 'c%d %d' % (d['cls'], d['score']), fill=col)
                    tag = os.path.basename(asset).split('.')[0].lower()
                    im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'examples', '%s_%s_%d.png' % (kind, tag, ids[s + j])))
                    shown += 1
    sp, sn = np.array(sp), np.array(sn)
    auc = float((sp[:, None] > sn[None, :]).mean() + 0.5 * (sp[:, None] == sn[None, :]).mean())
    r = res
    print('%s  %s  order=%s  %d positives / %d negatives' % (kind, asset, order, len(pos), len(neg)))
    print('  GT objects (>=2%% of frame): %d' % r['gt'])
    print('    matched IoU>=0.5 by a raw candidate with prob>=0.5 : %d (%.3f)' % (r['gt_iou'], r['gt_iou'] / r['gt']))
    print('    matched IoU>=0.5 by an exported firmware record    : %d (%.3f)' % (r['gt_iou_fw'], r['gt_iou_fw'] / r['gt']))
    print('    an exported record centre lies inside the GT box   : %d (%.3f)' % (r['gt_in'], r['gt_in'] / r['gt']))
    print('  exported records on positives: %d (%.2f / image; %d effective), centre inside a target GT box: %.3f '
          '(chance = mean GT box coverage %.3f)' % (r['fw_pos'], r['fw_pos'] / len(pos), r['fw_pos_eff'],
                                                    r['fw_pos_in'] / max(r['fw_pos'], 1), float(np.mean(r['cover']))))
    print('  exported records on negatives: %d (%.2f / image; %d effective); negative images with any record %.3f, '
          'with an effective record %.3f' % (r['fw_neg'], r['fw_neg'] / len(neg), r['fw_neg_eff'],
                                             r['neg_img_any'] / len(neg), r['neg_img_eff'] / len(neg)))
    print('  image-level AUC (max prob, positives vs negatives): %.3f' % auc)
    print('  class histogram of exported records  pos:', r['cls_pos'].tolist(), ' neg:', r['cls_neg'].tolist())
    print('  class x COCO category of the GT box containing the record centre (%s):' % ','.join(names))
    for k in range(K):
        print('     class %d: %s' % (k, cls_cat[k].tolist()))

if __name__ == '__main__':
    main()
