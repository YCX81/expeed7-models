# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Search output-bias adjustments of a bird (744) model at both of the camera's
Birds-mode threshold states: normal (800) and AF-held (600 / 600 / 400).

Runs the network once per photo, then applies candidate bias offsets directly to
the head outputs (a bias offset on the last layer is an additive shift of that
output channel). Offsets: presence channel (all classes), the three body-type
classes (0, 4, 5) together, and class 5 (whole bird) alone.
Usage: exp_bird_search.py <variant file name> <out json> [procs]
Set E7_ANCH=1 to search presence offsets per box size instead (five values per spec); E7_GRID overrides the grid.
Env as evalkit: E7_COCO, E7_CUB, E7_OUT (bench_744.json, cub_744.json), E7_MODELS, E7_MAIN.
"""
import sys, json, itertools, os
import multiprocessing as mp
import numpy as np, torch
import evalkit, runner, decode, analyze

EYE = 801
INF = 10 ** 6
# idle: admission without the flag. af: admission with the flag. af_track: with the flag, subject already
# tracked (eyes 800). af_start: what may START a track with the flag (strict >): classes 0 and 4 above 700,
# head above 800, class 5 never; eyes assumed not to start a track.
MODES = {'idle': [800, 800, EYE, EYE, 800, 800], 'af': [600, 800, EYE, EYE, 600, 400],
         'af_track': [600, 800, 800, 800, 600, 400], 'af_start': [701, 801, INF, INF, 701, INF],
         # same, if eye records can start a track too (their bank is in the track-start loop; not settled)
         'af_start_eye': [701, 801, 801, 801, 701, INF], 'idle_start_eye': [801, 801, 801, 801, 801, 801]}
EXT = [8, 16, 1, 1, 8, 8]
CONDS = ('clean', 'noise', 'dark', 'blur', 'small')
ANCH = bool(os.environ.get('E7_ANCH'))


def adm(x, m):
    c = int(x[5])
    return x[4] >= MODES[m][c] and max(x[2], x[3]) >= EXT[c]


def evaluate(spec):
    """spec = [presence, body (classes 0, 4), class 5 extra, head (class 1), eyes (classes 2, 3)]"""
    p, b, c5, hd, ey = (0, 0, 0, 0, 0) if ANCH else (list(spec) + [0, 0])[:5]
    F = S.T.fields
    acc = {}
    for (r, _), h in zip(S.items, H):
        h = [a.copy() for a in h]
        if ANCH:                      # spec = presence offset per anchor (fine map: anchors 0, 1; coarse: 2, 3, 4)
            for st, a in enumerate(h):
                for an in range(a.shape[0] // F):
                    a[an * F + 4] += spec[(2 if st else 0) + an]
            p = b = c5 = hd = ey = 0
        for a in h:
            a[4::F] += p
            for c in (0, 4):
                a[5 + c::F] += b
            a[10::F] += b + c5
            a[6::F] += hd
            a[7::F] += ey
            a[8::F] += ey
        cam = decode.decode(*h, T=S.T)[0]
        half = r['img'] % 2
        for m in MODES:
            ok = [x for x in cam if adm(x, m)]
            k = (r['set'], r['cond'], m, half)
            if r['pos']:
                gts = [g for g in r['gt'] if not g[4]]
                if not gts:
                    continue
                hit = [x for x in ok if any(analyze.inside(x, g) for g in gts)]
                acc.setdefault(k + ('found',), []).append(bool(hit))
                acc.setdefault(k + ('body',), []).append(any(x[5] in (0, 4, 5) for x in hit))
                acc.setdefault(k + ('head',), []).append(any(x[5] == 1 for x in hit))
                if r['set'] == 'birds' and r.get('eyes'):
                    acc.setdefault(k + ('eye',), []).append(any(x[5] in (2, 3) and evalkit.near_eye(x, r) for x in ok))
            else:
                acc.setdefault(k + ('clean',), []).append(not ok)
                acc.setdefault(k + ('fp',), []).append(len(ok))
                acc.setdefault(k + ('fp_head',), []).append(sum(x[5] == 1 for x in ok))
                acc.setdefault(k + ('fp_body',), []).append(sum(x[5] in (0, 4, 5) for x in ok))
    out = {}
    for k, v in acc.items():
        out['|'.join(map(str, k))] = [int(np.sum(v)), len(v)]
    return dict(spec=spec, acc=out)


if __name__ == '__main__':
    fn, outp = sys.argv[1], sys.argv[2]
    procs = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    torch.set_num_threads(6)
    S = evalkit.Set('744', conds=CONDS, n_pos=10 ** 6, n_neg=10 ** 6, cub_n=10 ** 6, cub_conds=CONDS)
    print('items', len(S.items), flush=True)
    body = S.stock_body if fn == 'stock' else runner.load_pair(evalkit.ROOT, '744', fn)[1]
    H = S.heads(body)
    print('heads done', flush=True)
    if os.environ.get('E7_GRID'):
        grid = json.loads(os.environ['E7_GRID'])
    elif ANCH:      # per-box-size presence offsets: fine map sizes 0, 1; coarse map size 0; coarse sizes 1 and 2 together
        grid = [[a0, a1, a2, a3, a3] for a0, a1, a2, a3 in itertools.product(
            (0, 0.5, 0.75, 1.0), (0, 0.25, 0.5, 0.75), (0, 0.25, 0.5), (0, 0.25, 0.5))]
    else:
        grid = [list(s) for s in itertools.product((0, 0.25, 0.5, 0.75, 1.0), (0, -0.25, -0.5, -0.75, -1.0), (0, -0.5, -1.0))]
    if ANCH and any(len(g) != 5 for g in grid):
        raise SystemExit('E7_ANCH needs five offsets per spec (two fine-map sizes, three coarse-map sizes)')
    torch.set_num_threads(1)
    res = []
    with mp.get_context('fork').Pool(procs) as pool:
        for i, r in enumerate(pool.imap_unordered(evaluate, grid)):
            res.append(r)
            if i % 10 == 0:
                print('done', i + 1, len(grid), flush=True)
    json.dump(dict(model=fn, results=res), open(outp, 'w'))
    print('written', outp)
