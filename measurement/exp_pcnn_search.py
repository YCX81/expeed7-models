# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Search presence-bias offsets per box size for the Animal (740) or Vehicle (750) accelerator model
at every camera state that scores it.

740: 'animal' = Subject detection Animal, nothing followed (classes 0, 1 at 900; 6, 7 at 800);
     'auto'   = Subject detection Auto in video or idle stills (body and head classes at 950);
     'track'  = an animal already followed (800).
750: 'search' = Vehicle or Auto, nothing followed (950); 'track' = followed (800).
754: 'search' = Airplanes, nothing followed (950); 'track' = followed (800).
The network runs once per photo; a bias offset on the last layer is an additive shift of that output
channel, so candidates are applied to the cached head outputs.
Usage: exp_pcnn_search.py 740|750|754 <model file name|stock> <out json> [procs]
Env as evalkit: E7_COCO, E7_OUT (bench_<job>.json), E7_MODELS, E7_MAIN. E7_GRID overrides the grid
(list of specs, one offset per box size: fine-map sizes first, then coarse-map sizes).
"""
import sys, json, itertools, os
import multiprocessing as mp
import numpy as np, torch
import evalkit, runner, decode, analyze

E = 801
MODES = {'740': {'animal': [900, 900, E, E, E, E, 800, 800, E, E], 'auto': [950, 950, E, E, E, E, 950, 950, E, E],
                 'track': [800] * 10},
         '750': {'search': [950] * 8, 'track': [800] * 8},
         '754': {'search': [950] * 3, 'track': [800] * 3}}
EXT = {'740': [8, 8, 1, 1, 1, 1, 8, 8, 1, 1], '750': [8] * 8, '754': [8] * 3}
CONDS = ('clean', 'noise', 'dark', 'blur', 'small')


def evaluate(spec):
    F = S.T.fields
    acc = {}
    for (r, _), h in zip(S.items, H):
        h = [a.copy() for a in h]
        k = 0
        for a in h:
            for an in range(a.shape[0] // F):
                a[an * F + 4] += spec[k]
                k += 1
        cam = decode.decode(*h, T=S.T)[0]
        half = r['img'] % 2
        for m, th in MODES[JOB].items():
            ok = [x for x in cam if x[4] >= th[min(int(x[5]), len(th) - 1)]
                  and max(x[2], x[3]) >= EXT[JOB][min(int(x[5]), len(th) - 1)]]   # as host.admitted
            key = (r['cond'], m, half)
            if r['pos']:
                gts = [g for g in r['gt'] if not g[4]]
                if not gts:
                    continue
                acc.setdefault(key + ('found',), []).append(any(analyze.inside(x, g) for x in ok for g in gts))
            else:
                acc.setdefault(key + ('clean',), []).append(not ok)
                acc.setdefault(key + ('fp',), []).append(len(ok))
    return dict(spec=spec, acc={'|'.join(map(str, k)): [int(np.sum(v)), len(v)] for k, v in acc.items()})


if __name__ == '__main__':
    JOB, fn, outp = sys.argv[1:4]
    procs = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    torch.set_num_threads(6)
    S = evalkit.Set(JOB, conds=CONDS, n_pos=10 ** 6, n_neg=10 ** 6)
    print('items', len(S.items), flush=True)
    body = S.stock_body if fn == 'stock' else runner.load_pair(evalkit.ROOT, JOB, fn)[1]
    H = S.heads(body)
    n = sum(a.shape[0] // S.T.fields for a in H[0])
    print('heads done; box sizes per map:', [a.shape[0] // S.T.fields for a in H[0]], flush=True)
    if os.environ.get('E7_GRID'):
        grid = json.loads(os.environ['E7_GRID'])
    else:
        grid = [list(s) for s in itertools.product(*[(-0.5, 0, 0.5, 1.0)] * n)] if n <= 4 else [
            list(s) for s in itertools.product(*[(-0.5, 0, 0.5)] * n)]
    assert all(len(g) == n for g in grid), 'each spec needs %d offsets' % n
    torch.set_num_threads(1)
    res = []
    with mp.get_context('fork').Pool(procs) as pool:
        for i, r in enumerate(pool.imap_unordered(evaluate, grid)):
            res.append(r)
            if i % 20 == 0:
                print('done', i + 1, len(grid), flush=True)
    json.dump(dict(job=JOB, model=os.path.basename(fn), results=res), open(outp, 'w'))
    print('written', outp)
