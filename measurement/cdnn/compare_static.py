# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Static comparison of two CDNN assets (stock vs replacement): structure, parameter arrays, weight statistics.

    python compare_static.py STOCK REPLACEMENT
"""
import sys
import numpy as np
from cdnn_model import load_asset

def main():
    a, b = load_asset(sys.argv[1]), load_asset(sys.argv[2])
    da, db = open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read()
    print('sizes', len(da), len(db), ' identical bytes: %d of %d' % (sum(x == y for x, y in zip(da, db)), min(len(da), len(db))))
    print('input LSB scale', a.in_scale, b.in_scale)
    for La, Lb in zip(a.layers, b.layers):
        if La.kind != 'conv':
            continue
        C = La.cout
        assert (La.name, La.cout, La.cin, La.k, La.stride, La.act, La.pool, La.lanes) == (Lb.name, Lb.cout, Lb.cin, Lb.k, Lb.stride, Lb.act, Lb.pool, Lb.lanes)
        same = lambda f: int((getattr(La, f)[:C] != getattr(Lb, f)[:C]).sum())
        wa, wb = La.W[:C].astype(np.int64), Lb.W[:C].astype(np.int64)
        # worst-case accumulator if every input were at full scale (static bound on overflow)
        bound = lambda L, w: (np.abs(w).reshape(C, -1).sum(1) * 32767 + np.abs(L.bias[:C])).max() / 2.0 ** 31
        sat = lambda w: int((np.abs(w) >= 32767).sum() + (w == -32768).sum())
        print('%-13s changed: W %7d/%-7d (%.1f%%) bias %3d shiftA %3d mult %3d shiftB %3d extra %3d lim %3d | '
              'W at +-32767: %d -> %d | max|W| %5d -> %5d | mean|W| %.0f -> %.0f | worst-case acc / 2^31: %.2f -> %.2f | '
              's_acc changed %d, max rel %.3g' % (
                  La.name, int((wa != wb).sum()), wa.size, 100 * (wa != wb).mean(), same('bias'), same('shiftA'),
                  same('mult'), same('shiftB'), same('extra'), same('lim_lo') + same('lim_hi'), sat(wa), sat(wb),
                  np.abs(wa).max(), np.abs(wb).max(), np.abs(wa).mean(), np.abs(wb).mean(), bound(La, wa), bound(Lb, wb),
                  int((La.s_acc != Lb.s_acc).sum()), float(np.abs(Lb.s_acc / La.s_acc - 1).max())))
        if La.is_output:
            print('              stored output scales changed: %d of %d; derived-vs-stored max rel err: stock %.2e, replacement %.2e' % (
                int((La.s_out_rec != Lb.s_out_rec).sum()), C, np.abs(La.s_out / La.s_out_rec - 1).max(), np.abs(Lb.s_out / Lb.s_out_rec - 1).max()))
            print('              bias (real) of objectness channels: stock %s  replacement %s' % (
                np.round((La.bias[:C] * La.s_acc)[[4, C // 2 + 4]], 2).tolist(), np.round((Lb.bias[:C] * Lb.s_acc)[[4, C // 2 + 4]], 2).tolist()))

if __name__ == '__main__':
    main()
