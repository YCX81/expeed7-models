# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Write an adjusted copy of a CDNN (XM6NeuPro QDATA) asset: add constants to output-layer logits by changing the
int32 bias of the affected output channels. Nothing else in the file is touched.

    python make_adjusted_cdnn.py animal|vehicle IN.BIN OUT.BIN                 # the recommended offsets below
    python make_adjusted_cdnn.py animal|vehicle IN.BIN OUT.BIN m,slot,ch=+0.5 ...

Offset keys: map (0 = 24x16 output, 1 = 12x8 output), anchor slot within the map (0, 1), channel within the
anchor (0..3 box, 4 objectness, 5+k class k). 'obj=+d' is shorthand for the objectness channel of all four anchors.

Arithmetic (NOTES.md): acc = sum(w*x) + bias (int32), real value of one accumulator LSB = s_acc[c] (float32 in
the layer's graph record), output = ((acc >> shiftA) * mult) >> (shiftB + extra), one output LSB = s_out[c].
A logit offset d is therefore delta_bias = round(d / s_acc[c]); the rounding error is at most s_acc/2 (about 1e-8
logit), far below one output LSB (1e-4 .. 1e-3 logit), so the achieved step is in practice d rounded to the
output LSB. The script prints, per channel: old and new bias, the achieved offset, the output LSB and the logit
at which the channel saturates (stored upper limit), and refuses a change that leaves int32.

Container: header "XM6NeuPro", u32 graph-section size at 0x40 and u32 data-section size at 0x44; neither changes.
There is no checksum in the container: the stock and replacement files differ in over 500,000 bytes, all inside
weight / bias / limit arrays, while the header, graph section and the three sub-table headers are byte-identical.
(Whether the firmware package or loader around the asset carries its own checksum is a separate matter.)
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cdnn_model import parse_asset

# recommended settings from search_host.py (see RESULTS.md, "Auto thresholds")
RECOMMENDED = {
    # objectness per (map, anchor slot): head/eye anchors up more than the body anchors
    'animal': {(0, 0, 4): 0.75, (0, 1, 4): 1.0, (1, 0, 4): 0.25, (1, 1, 4): 0.25},
    # objectness down on all four anchors
    'vehicle': {(0, 0, 4): -0.75, (0, 1, 4): -1.0, (1, 0, 4): -1.0, (1, 1, 4): -0.5},
}
# cautious animal alternative: body anchor (map 1, slot 0) untouched
ALTERNATIVE = {'animal_cautious': {(0, 0, 4): 0.75, (0, 1, 4): 0.75, (1, 1, 4): 0.25}}


def parse_spec(args):
    off = {}
    for a in args:
        k, v = a.split('=')
        if k == 'obj':
            for m in (0, 1):
                for s in (0, 1):
                    off[(m, s, 4)] = off.get((m, s, 4), 0.0) + float(v)
        else:
            key = tuple(int(t) for t in k.split(','))
            off[key] = off.get(key, 0.0) + float(v)
    return off


def adjust(det, src, dst, offsets, quiet=False):
    data = bytearray(open(src, 'rb').read())
    orig = bytes(data)
    layers = parse_asset(src)
    heads = [L for L in layers if L.kind == 'conv' and L.act == 0]          # map 0, map 1
    assert len(heads) == 2
    K = heads[0].cout // 2 - 5
    assert K == (10 if det == 'animal' else 8), 'asset does not match detector'
    changed = []
    for (m, slot, ch), d in sorted(offsets.items()):
        if not d:
            continue
        L = heads[m]
        c = slot * (5 + K) + ch
        assert 0 <= c < L.cout
        pos = L.file_off['bias'] + 4 * c
        old = int(np.frombuffer(orig, '<i4', 1, pos)[0])
        assert old == int(L.bias[c])
        step = int(round(d / L.s_acc[c]))
        new = old + step
        if not -2 ** 31 <= new < 2 ** 31:
            raise SystemExit('bias of map %d slot %d channel %d would leave int32' % (m, slot, ch))
        data[pos:pos + 4] = np.int32(new).tobytes()
        sat = float(L.lim_hi[c] * 2.0 ** L.shiftA[c] * L.s_acc[c])
        changed.append(dict(map=m, slot=slot, ch=ch, layer=L.name, file_offset=pos, old=old, new=new,
                            want=d, got=step * float(L.s_acc[c]), out_lsb=float(L.s_out[c]), saturates_at=sat,
                            old_bias_logit=old * float(L.s_acc[c])))
    nbytes = sum(a != b for a, b in zip(orig, data))
    assert len(data) == len(orig)
    open(dst, 'wb').write(bytes(data))
    # re-read: the only differences are the bias words written above
    chk = open(dst, 'rb').read()
    diff = np.nonzero(np.frombuffer(orig, 'u1') != np.frombuffer(chk, 'u1'))[0]
    allowed = set()
    for r in changed:
        allowed |= set(range(r['file_offset'], r['file_offset'] + 4))
    assert set(diff.tolist()) <= allowed
    parse_asset(dst)                                                        # still parses, sizes consistent
    if not quiet:
        print('%s -> %s: %d bias words changed, %d bytes differ, length %d unchanged' % (src, dst, len(changed), nbytes, len(chk)))
        print('map slot ch  layer         file offset   old bias     new bias     wanted   achieved    output LSB  bias logit old->new  saturates at')
        for r in changed:
            print('%3d %4d %2d  %-12s  0x%08x  %11d  %11d  %+7.3f  %+9.6f  %.6f    %+6.2f -> %+6.2f      +%.1f' % (
                r['map'], r['slot'], r['ch'], r['layer'], r['file_offset'], r['old'], r['new'], r['want'], r['got'],
                r['out_lsb'], r['old_bias_logit'], r['old_bias_logit'] + r['got'], r['saturates_at']))
    return changed, nbytes


if __name__ == '__main__':
    det, src, dst = sys.argv[1:4]
    offsets = parse_spec(sys.argv[4:]) if len(sys.argv) > 4 else RECOMMENDED[det]
    if not offsets:
        raise SystemExit('no offsets given')
    adjust(det, src, dst, offsets)
