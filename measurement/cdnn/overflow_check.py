# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Per-layer overflow counters of the integer simulation, stock vs replacement, on the same COCO images.

    python overflow_check.py animal|vehicle STOCK REPLACEMENT [N_pos=100] [N_neg=100] [leaky]
"""
import sys
import numpy as np
from cdnn_model import load_asset, LEAKY_SLOPE
from cdnn_decode import load_tables, decode_firmware
import coco_subset as cs

def run(net, x):
    tot = {}; outs = [[], []]
    for s in range(0, len(x), 25):
        o, st = net.forward_int(x[s:s + 25])
        for m in range(2): outs[m].append(o[m])
        for k, v in st.items():
            t = tot.setdefault(k, {})
            for f, val in v.items():
                if f == 'per_channel_lim': t[f] = t.get(f, 0) + val
                elif f == 'max_abs_acc_bits': t[f] = max(t.get(f, 0), val)
                else: t[f] = t.get(f, 0) + val
    return [np.concatenate(o) for o in outs], tot

def main():
    kind, pa, pb = sys.argv[1:4]
    npos = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    nneg = int(sys.argv[5]) if len(sys.argv) > 5 else 100
    leaky = float(sys.argv[6]) if len(sys.argv) > 6 else LEAKY_SLOPE
    pos, neg = cs.select(kind, npos, nneg)
    x = np.stack([cs.load(i, kind)[0] for i in pos + neg])
    tab = load_tables(kind)
    res = {}
    for tag, p in (('stock', pa), ('replacement', pb)):
        net = load_asset(p, leaky=leaky)
        outs, st = run(net, x)
        of = [np.concatenate([net.forward_float(x[s:s + 50])[m] for s in range(0, len(x), 50)]) for m in range(2)]
        nrec_i = sum(len(decode_firmware([o[i] for o in outs], tab)[0]) for i in range(len(x)))
        nrec_f = sum(len(decode_firmware([o[i] for o in of], tab)[0]) for i in range(len(x)))
        res[tag] = st
        print('%s %s: %d images, leaky %.4f; integer-vs-float output correlation %.5f / %.5f; exported records integer %d, float %d' % (
            kind, tag, len(x), leaky, np.corrcoef(outs[0].ravel(), of[0].ravel())[0, 1], np.corrcoef(outs[1].ravel(), of[1].ravel())[0, 1], nrec_i, nrec_f))
    fields = ['acc32', 'pre16', 'lim_pos', 'lim_neg', 'out16', 'negprod16']
    print('%-13s %11s | %s | max|acc| bits' % ('layer', 'values', ' | '.join('%-19s' % (f + ' stock->repl') for f in fields)))
    tot = {f: [0, 0] for f in fields}
    for k in res['stock']:
        a, b = res['stock'][k], res['replacement'][k]
        print('%-13s %11d | %s | %.1f -> %.1f' % (k, a['n'], ' | '.join('%8d -> %-7d' % (a[f], b[f]) for f in fields), a['max_abs_acc_bits'], b['max_abs_acc_bits']))
        for f in fields: tot[f][0] += a[f]; tot[f][1] += b[f]
    print('%-13s %11s | %s' % ('TOTAL', '', ' | '.join('%8d -> %-7d' % tuple(tot[f]) for f in fields)))

if __name__ == '__main__':
    main()
