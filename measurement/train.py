# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Fine-tune a detector in place (same structure, only weights and biases change).

Method ("label-filtered distillation with degraded inputs"):
  * the target for each photo is what the reference model(s) output on the CLEAN photo,
    so the scores the camera's tables expect are preserved;
  * where two reference models are given, each grid cell takes the one that is more
    confident there (per job rules below);
  * hand-drawn labels are used only to silence targets that fall outside any labelled
    subject (and on photos without the subject), which removes false alarms;
  * the student sees the photo darkened / noisy / blurred / low-contrast, so it learns to
    give the clean-photo answer in poor conditions.

Usage: train.py <job> <out body file> [steps] [batch] [lr]
Env: E7_MODELS, E7_MAIN, E7_TRAIN (COCO train dir with annotations/ and train2017/),
     E7_CUB (for 744), E7_INIT (variant file or 'stock'), E7_TEACHERS (comma list), E7_NTRAIN
"""
import sys, os, json, time
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageFilter
import runner, tnet, bench, decode

job, outp = sys.argv[1], sys.argv[2]
steps = int(sys.argv[3]) if len(sys.argv) > 3 else 400
BS = int(sys.argv[4]) if len(sys.argv) > 4 else 32
lr = float(sys.argv[5]) if len(sys.argv) > 5 else 1e-4
ROOT, MAIN, TRAIN = os.environ['E7_MODELS'], os.environ['E7_MAIN'], os.environ['E7_TRAIN']
NTRAIN = int(os.environ.get('E7_NTRAIN', 2400))
torch.set_num_threads(int(os.environ.get('E7_THREADS', 6)))
torch.manual_seed(0)
rng = np.random.default_rng(0)
J = bench.JOBS[job]
fields = decode.TABLES[job]['fields']
default_variant = list(J['variants'].values())[0]
init = os.environ.get('E7_INIT', default_variant)
teachers = os.environ.get('E7_TEACHERS', 'stock,' + default_variant).split(',')
MARGIN = float(os.environ.get('E7_MARGIN', 16))

c, _ = runner.load_pair(ROOT, job)


def body_of(name):
    return c['body'] if name == 'stock' else runner.load_pair(ROOT, job, name)[1]


# ---------- data ----------
ann = json.load(open(TRAIN + '/annotations/instances_train2017.json'))
cats = {x['name']: x['id'] for x in ann['categories']}
P = {cats[n] for n in J['pos']}
X = {cats[n] for n in J['neg_excl']}
have = set(os.listdir(TRAIN + '/train2017'))
by = {}
for a in ann['annotations']:
    by.setdefault(a['image_id'], []).append(a)
pos, neg = [], []
for im in ann['images']:
    if im['file_name'] not in have:
        continue
    cs = {a['category_id'] for a in by.get(im['id'], [])}
    if cs & P:
        pos.append(im)
    elif not cs & X:
        neg.append(im)
del ann
rng.shuffle(pos); rng.shuffle(neg)
npos = min(len(pos), NTRAIN * 2 // 3)
items = [(TRAIN + '/train2017/' + im['file_name'], [a for a in by[im['id']] if a['category_id'] in P]) for im in pos[:npos]]
items += [(TRAIN + '/train2017/' + im['file_name'], []) for im in neg[:NTRAIN - npos]]
if job == '744' and os.environ.get('E7_CUB'):
    cub = os.environ['E7_CUB']
    names = dict(l.split() for l in open(cub + '/images.txt'))
    split = dict(l.split() for l in open(cub + '/train_test_split.txt'))
    boxes = {l.split()[0]: [float(v) for v in l.split()[1:]] for l in open(cub + '/bounding_boxes.txt')}
    ids = [i for i in names if split[i] == '1']
    rng.shuffle(ids)
    items += [(f'{cub}/images/{names[i]}', [dict(bbox=boxes[i])]) for i in ids[:int(os.environ.get('E7_NCUB', 1200))]]
print(job, 'training photos', len(items), 'with subject', sum(1 for i in items if i[1]), flush=True)

imgs, gts = [], []
for path, aa in items:
    im, box = bench.load(path)
    imgs.append(np.asarray(im).transpose(2, 0, 1).copy())
    gts.append(bench.gts_for(aa, box) if aa else [])
imgs = np.stack(imgs)

# ---------- targets ----------
outs_desc = c['outputs']
t0 = time.time()
tout = []
for name in teachers:
    net = runner.Net(body_of(name), outs_desc)
    acc = None
    for s in range(0, len(imgs), 16):
        o = net(torch.from_numpy(imgs[s:s + 16].astype(np.float32) / 256))
        o = [torch.as_tensor(h).float() for h in o]
        acc = [[h] for h in o] if acc is None else [a + [h] for a, h in zip(acc, o)]
    tout.append([torch.cat(a) for a in acc])
print('reference outputs %.0fs' % (time.time() - t0), flush=True)

nh = len(tout[0])
target = []
allow = []
for hi in range(nh):
    hs = [t[hi] for t in tout]
    n, C, H, W = hs[0].shape
    na = C // fields
    tg = hs[0].clone()
    for an in range(na):
        sl = slice(an * fields, (an + 1) * fields)
        if len(hs) > 1:
            if job == '744' and not (hi == 0 and an == 0):
                continue                     # bird body/head anchors: stock layout only
            better = hs[1][:, an * fields + 4] > hs[0][:, an * fields + 4]
            tg[:, sl] = torch.where(better[:, None], hs[1][:, sl], hs[0][:, sl])
    # cells allowed to fire: centre within a labelled subject (plus margin)
    ys = (torch.arange(H) + 0.5) / H * 256
    xs = (torch.arange(W) + 0.5) / W * 384
    ok = torch.zeros(n, H, W, dtype=torch.bool)
    for i, g in enumerate(gts):
        for b in g:
            ok[i] |= ((ys[:, None] >= b[1] - MARGIN) & (ys[:, None] <= b[3] + MARGIN) &
                      (xs[None, :] >= b[0] - MARGIN) & (xs[None, :] <= b[2] + MARGIN))
    target.append(tg)
    allow.append(ok)
    for an in range(na):
        p = torch.sigmoid(tg[:, an * fields + 4])
        print('head', hi, 'anchor', an, 'reference fires in %.3f%% of allowed cells, %.4f%% of other cells' %
              (100 * float((p[ok] > 0.3).float().mean()), 100 * float((p[~ok] > 0.3).float().mean())), flush=True)

POSW = float(os.environ.get('E7_POSW', 20))
LOW = float(os.environ.get('E7_LOW', -6.0))       # presence logit forced on cells outside subjects


def augment(x):
    """x uint8 [n,3,256,384] -> float [0,1) degraded like poor shooting conditions."""
    out = np.empty(x.shape, np.float32)
    for i in range(len(x)):
        a = x[i]
        k = rng.random()
        if rng.random() < 0.3:
            im = Image.fromarray(a.transpose(1, 2, 0)).filter(ImageFilter.GaussianBlur(float(rng.uniform(0.5, 3.0))))
            a = np.asarray(im).transpose(2, 0, 1)
        lin = (a.astype(np.float32) / 255) ** 2.2
        if k < 0.25:
            pass
        elif k < 0.65:                       # under-exposed with sensor-like noise
            gain = 2.0 ** -rng.uniform(1, 4.5)
            lin = lin * gain
            lin = lin + rng.normal(size=lin.shape).astype(np.float32) * np.sqrt(0.004 * lin + 0.0001) * rng.uniform(0.3, 1.5)
        elif k < 0.85:                       # noise at normal exposure
            lin = lin + rng.normal(size=lin.shape).astype(np.float32) * np.sqrt(0.02 * lin + 0.0008) * rng.uniform(0.3, 1.5)
        else:                                # flat, hazy
            lin = lin * rng.uniform(0.4, 0.8) + rng.uniform(0.0, 0.3)
        if rng.random() < 0.3:               # colour cast
            lin = lin * rng.uniform(0.75, 1.25, size=(3, 1, 1)).astype(np.float32)
        out[i] = np.clip(lin, 0, 1) ** (1 / 2.2) * (255 / 256)
    return torch.from_numpy(out)


model = tnet.TNet(body_of(init), outs_desc)
model.fit_canvas()
W0, B0 = model.W.detach().clone(), model.B.detach().clone()
opt = torch.optim.Adam(model.parameters(), lr=lr)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps, pct_start=0.1)
t0 = time.time()
for step in range(steps):
    idx = rng.choice(len(imgs), BS, replace=False)
    x = augment(imgs[idx])
    outs = model(x)
    loss_p = loss_c = loss_b = 0.
    for hi in range(nh):
        o, tg, ok = outs[hi], target[hi][idx], allow[hi][idx]
        na = o.shape[1] // fields
        for an in range(na):
            b = an * fields
            tp_logit = torch.where(ok, tg[:, b + 4], torch.clamp(tg[:, b + 4], max=LOW))
            tp = torch.sigmoid(tp_logit)
            w = 1 + POSW * tp
            loss_p = loss_p + (F.binary_cross_entropy_with_logits(o[:, b + 4], tp, reduction='none') * w).mean()
            tc = torch.sigmoid(tg[:, b + 5:b + fields])
            loss_c = loss_c + (F.binary_cross_entropy_with_logits(o[:, b + 5:b + fields], tc, reduction='none') * tp[:, None]).mean()
            loss_b = loss_b + (F.smooth_l1_loss(o[:, b:b + 4], tg[:, b:b + 4], reduction='none') * tp[:, None]).mean()
    reg = ((model.W - W0) ** 2).mean() * float(os.environ.get('E7_REG', 0))
    loss = loss_p + 5 * loss_c + 5 * loss_b + reg
    opt.zero_grad()
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
    opt.step()
    sched.step()
    if step % 20 == 0 or step == steps - 1:
        print('step %d loss %.5f (presence %.5f class %.5f box %.5f) %.0fs' % (step, float(loss), float(loss_p), float(loss_c), float(loss_b), time.time() - t0), flush=True)
    if (step + 1) % 200 == 0 or step == steps - 1:
        open(outp, 'wb').write(model.to_body())
print('largest weight change %.4f, largest weight %.2f' % (float((model.W - W0).abs().max()), float(model.W.abs().max())))
