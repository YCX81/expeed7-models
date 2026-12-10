# CDNN animal / vehicle detectors: offline runner notes

Scope: the two XM6NeuPro (CEVA NeuPro-S, INT16, Darknet-derived) QDATA assets. Stock `qdata_animal.bin`
(sha256 418f21fa...), `qdata_vehicle.bin` (1a14b38f...); replacements `QDATA_ANI.BIN` (a897c679...),
`QDATA_VEH.BIN` (b8a6e295...). Assets are read as bytes only. Tables come from the CDNN ELF inside
Z6III C2.01 `MAIN.raw` (ELF sha256 c7787ced...). Everything below marked E is established from bytes or
from behaviour that only one reading explains; A is assumed; I is inferred from indirect evidence.

## Files

| file | purpose |
|---|---|
| `cdnn_model.py` | asset parser, float and integer forward passes, `preprocess` |
| `cdnn_decode.py` | postprocessor: `decode_firmware`, `decode_raw` |
| `extract_tables.py`, `cdnn_tables.npz` | anchors, thresholds, Cv tables pulled from the ELF |
| `coco_subset.py` | COCO val2017 image selection and box mapping into the 384x256 crop |
| `sanity_eval.py` | sanity numbers and annotated PNGs (`examples/`) |
| `overflow_check.py` | per-layer integer overflow counters, stock vs replacement |
| `compare_static.py` | static diff of two assets |
| `check_conventions.py`, `check_slope.py` | evidence scripts for padding side, orientation, input order, leaky slope |

## Asset layout

Header: `+0x04 "XM6NeuPro"`, `+0x40 u32` graph-section size, `+0x44 u32` data-section size, file = 0x40 + both (E).
Graph section: converter name `Darkent2Caffe`, connection records, then one record per layer (`data`,
`layerN-conv`, `layerN-maxpool`). Offsets from the byte after the name's NUL (E unless noted):

- `+2 u32` level, `+6 u8` input count, `+7 u32` input record index
- conv: `+31 u8` output-scale flag, `+34 u32` cout, `+58` cout x float32 output LSB scales when flagged
- conv block (at +58, or after the scales): `u32 cout, u8 0, u8 act, u8 0, u8 kh, u8 kw`, then u32 words
  `1, 1, stride, stride, 0, pad x4, ..., [11] fused-pool flag, [13] pool size`. act 2 = "Leaky Relu", 0 = none
  (the ELF's activation name table is `..., Leaky Relu, PRelu, TanH, Power, BN, HardSwish`).
- cout x float32 accumulator LSB scales `s_acc`, 8 bytes, trailer `01 01 ff ff 7f ff ff ff 7f 7f`
- data record: `+56 float32` input LSB scale 3.08228e-5, `+65 u32 384, u32 256`

Data section: one sub-table per accelerator segment (animal layers 1-9 / 10-13 / 17-20). Marker
`5A A5 A5 5A` sits at base+0x3c; `base+8 u32` layer count; per layer 11 x u32 at `base+0x50+44*i`, all relative
to base (E): weights (int16), bias (int32), limits (int16 lo,hi pairs), shiftA (u8), mult (int16), shiftB (u8),
0, extra (int8), tile command table, tile count, tile pointer table (pairs: 0x50-byte command, 0x830-byte
register block). Parameter arrays are padded to a multiple of 16 channels.
Register block fields used: `+0xae u8` 0x11 = 16-lane, 0x21 = 32-lane weight format (E, agrees with the tap
periodicity of the raw weights); `+0xd0 = 0x1022` on exactly the layers that need de-interleaved input (E);
`+0xf4` bit 29 set on leaky layers; `+0xf8` low half 0x200 on leaky layers (see slope).

Weight storage (E: only these give activations inside the stored limits in every layer, both stock assets,
and working detections):

- 1x1: `[oc/4][ic/4][oc%4][ic%4]`, rows padded to a multiple of 4
- 3x3 stride 1: `[oc/o][ic/4][ky*3+kx][oc%o][ic%4]`, o = 4 (16-lane) or 8 (32-lane; layer 6 only)
- 3x3 stride 2: `[oc/8][ic][ty][tx][oc%8][py][px]`, a 4x4 kernel at index (2*ty+py, 2*tx+px) whose row and
  column 3 are zero; symmetric padding 1 (matched box centres sit at dx +0.1, dy -0.2 px; the other two
  alignments shift them by 5-7 px)
- a 16-lane 3x3 layer fed by a 32-lane layer (layers 3, 5, 7) reads input slot t from producer channel
  `2*(t % (C/2)) + t // (C/2)`; all other layer pairs are in order

Topology (E): data 384x256x3 -> L1 3x3/2 16 -> L2 3x3/2 16 -> L3 16 -> L4 3x3/2 32 -> L5 32 -> L6 32 ->
L7 64 + fused 2x2 maxpool -> L9 64 -> L10 64 -> L11 128 -> L12 128 -> L13 1x1 linear, output 24x16;
branch from L9: 2x2 maxpool -> L17 64 -> L18 64 (vehicle 128) -> L19 96 (animal only) -> 1x1 linear,
output 12x8. All 3x3 layers are leaky. Outputs: 30 channels (animal) or 26 (vehicle).

## Arithmetic

Per output channel c (integer path of `forward_int`):

    acc = sum(w * x) + bias[c]                     int32; observed max |acc| is 2^29.0..2^30.6 in every layer
    t   = acc >> shiftA[c]
    t   = clamp(t, lo[c], hi[c])
    t   = floor(t * slope) if leaky and t < 0
    y   = (t * mult[c]) >> (shiftB[c] + extra[c])   saturated to int16, then pooling

- E: real value of one output LSB = `s_acc * 2^(shiftA+shiftB+extra) / mult`; it reproduces the stored
  output scales of layers 9, 13, 20 (and vehicle 9, 13, 19) to 2.7e-5 relative.
- E: `hi = floor(2^(29+extra)/mult)` (within 1), the value at which y reaches 32767. Stock `lo` is
  `-(hi+1)` when extra = 0, `-8*(hi+1)` when extra = -3, and -32768 when extra is -1 or -2.
- I: slope = 0.125. Evidence: the `-8*(hi+1)` rule; 0x200 in register word +0xf8 of every leaky layer
  (0.125 in Q4.12, and the runtime rejects PReLU coefficients outside [-8,8)); stock detection quality on COCO
  peaks at 0.12-0.13 for both detectors. No slope constant exists in the graph record. Results are sensitive
  to it (see numbers at 0.1 below), so quote the slope with any absolute figure.
- A: order of operations, floor rounding, and saturation rather than wrap-around. The NeuPro datapath is
  hardware; it is not in the ELF. The stored (lo, hi) pairs are exactly the int16 output range, which argues
  for saturation.
- `forward_float` uses the same weights dequantized with the stored scales and no clamping; its outputs
  correlate 0.9994-0.9999 with the integer path.

## Input

- E: the DSP wrapper's buffer descriptor is 384 x 256, 8 bit, 3 planes, with float 1/256; the data record's
  LSB scale is 3.08228e-5. So real = pixel/256 and x_int = round(pixel/256/3.08228e-5) (about pixel * 126.7).
  No mean subtraction (an offset of -0.5 or a [-1,1] range degrades detection).
- I: plane order R,G,B. RGB beats BGR on stock weights (animal recall 0.479 vs 0.430, vehicle 0.255 vs 0.196);
  YCbCr fails. A: full-range sRGB-like data; what the camera actually feeds (gamma, colour space) is unknown.
- `preprocess(pil_image, order='RGB')` -> `(uint8 [3,256,384], crop_box)`: centre crop to 3:2, bilinear resize.

## Postprocessor (E, from `C{Animal,Vehicle}DetectionPostprocess_Main` and its tables)

Per map (24x16 then 12x8), per anchor (2 per map), planar channels `tx, ty, tw, th, obj, class logits`
(10 animal / 8 vehicle, independent sigmoids). Anchors in 384x256 px: animal (7,7), (60,60), (160,140),
(200,200); vehicle (11,11), (35,35), (90,90), (175,175). `cx = (sig(tx)+x)/W`, `cy = (sig(ty)+y)/H`,
`w = exp(tw)*aw/384`, `h = exp(th)*ah/256`. Skip cells with sig(obj) < 0.3. For each class that has a Cv table
for that (map, anchor): p = sig(obj)*sig(cls), skip if p < 0.5, score = position of p in the 1000-entry Cv row
(0..1000, floored at max(299, index where Cv >= 0.5) - 1). Keep the best class per cell, at most 32 candidates
in scan order (map, anchor, y, x), same-class pairwise suppression on centre distance (factor 0.8) before
sorting, sort by score, export at most 16 records. `ClassEffectiveTh` (animal 941/801, vehicle 981) travels
with the records to the host. Not established: qsort tie order.

The stock output biases confirm the channel layout: only the (map, anchor, class) triples that have Cv tables
carry live class channels; the rest sit near -10.

Class meaning is I, from which COCO category the records land on: animal 0 dog/cat/horse body, 1 dog/cat
head, 2-3 small parts on dogs, 4-5 small parts on cats (eyes), 6 bird body, 7 bird head, 8-9 bird small parts;
vehicle 0 car, 1 motorcycle/bicycle, 2 and 5 train/bus (whole and front), 3 and 6 airplane, 4 and 7 rare.

## Calling the runner

    from cdnn_model import load_asset, preprocess
    from cdnn_decode import load_tables, decode_firmware, decode_raw
    net = load_asset(path, leaky=0.125)                 # CdnnNet
    x, box = preprocess(pil_image)                      # uint8 [3,256,384], planes R,G,B
    outs = net.forward_float(x[None])                   # [N,C,16,24], [N,C,8,12] float32 logits
    outs, stats = net.forward_int(x[None], mode='saturate')   # or mode='wrap'
    tab = load_tables('animal')                         # or 'vehicle'
    dets, cands = decode_firmware([o[0] for o in outs], tab)
    raw = decode_raw([o[0] for o in outs], tab, min_prob=0.01, restrict_to_cv_pairs=True)

- `dets`: up to 16 dicts `cx, cy, w, h, x0, y0, x1, y1` (384x256 px), `score` 0..1000, `cls`, `effective`
  (score >= ClassEffectiveTh[cls]).
- `raw`: structured array `x0, y0, x1, y1` (px, unclipped), `prob` = obj * class probability, `obj`, `cls`,
  `map`, `anchor`, sorted by prob; no threshold beyond `min_prob`, no suppression. Use it for AP.
- `stats[layer]`: `n`, `acc32`, `pre16`, `lim`, `lim_pos`, `lim_neg`, `out16`, `negprod16`,
  `max_abs_acc_bits`, `per_channel_lim` (definitions in the `forward_int` docstring).

## Sanity numbers, stock weights

COCO val2017, 200 positives and 200 negatives per detector (seed 0), centre crop 3:2, 384x256, RGB, slope
0.125, float path. Records include heads and eyes, so IoU against whole-object boxes understates them.

| | animal | vehicle |
|---|---|---|
| GT objects >= 2 % of frame | 265 | 322 |
| GT matched IoU >= 0.5 by a raw candidate, prob >= 0.5 | 127 (0.479) | 82 (0.255) |
| GT matched IoU >= 0.5 by an exported record | 120 (0.453) | 78 (0.242) |
| GT with an exported record centre inside | 171 (0.645) | 95 (0.295) |
| exported records per positive image | 2.10 | 0.69 |
| record centres inside a target GT box (chance 0.351) | 0.924 | 0.899 |
| exported records per negative image | 0.43 | 0.03 |
| negative images with any / an effective record | 0.325 / 0.200 | 0.025 / 0.015 |
| image-level AUC, positives vs negatives | 0.837 | 0.845 |

At slope 0.1: animal recall 0.309, 1.16 records per positive image, 0.944 inside, 0.13 per negative image,
AUC 0.821; vehicle 0.143, 0.36, 0.959, 0.01, 0.814. Examples: `examples/*.png` (green = COCO box, red =
effective record, yellow = record below the effective threshold, label = class and score).

## Stock vs replacement

Static (`compare_static.py`): same size, graph section byte-identical (all float scales), register blocks
identical; shiftA, mult, shiftB, extra unchanged. Differences are confined to the weight, bias and limit
arrays: about 99 % of weights changed by small amounts, all biases changed, and the negative limit `lo` of
every channel with extra -1 or -2 was moved from -32768 to `-2^29/mult` (486 channels animal, 557 vehicle);
`hi` went down by 1-2 in 5 / 11 output-head channels. No weight reaches +-32767 in either.

Integer simulation on the same 200 images per detector (100 positive + 100 negative), slope 0.125,
totals over all layers, stock -> replacement:

| counter | animal | vehicle |
|---|---|---|
| accumulator outside int32 | 0 -> 0 | 0 -> 0 |
| t outside int16 after shiftA | 564 -> 1105 | 198 -> 65 |
| t above hi (positive clamp) | 7061 -> 5389 | 2734 -> 614 |
| t below lo (negative clamp) | 2802 -> 4073 | 951 -> 1060 |
| output outside int16 if no clamp were applied | 7322 -> 5419 | 2932 -> 1065 |

Neither file reaches zero on these images. Whether such values wrap or saturate on the device is not
established (A: saturate). Per-layer tables: `python overflow_check.py animal|vehicle STOCK REPLACEMENT`.
Layers where the replacement is worse: animal layer 18 (t outside int16 33 -> 679, negative clamp 239 -> 1291),
vehicle layer 19 output head (negative clamp 55 -> 451), vehicle layer 12 (negative clamp 2 -> 261).

Replacement behaviour on the sanity set (not a benchmark): animal recall 0.445, records per positive image
2.73, inside GT 0.875, per negative image 0.56, negative images with an effective record 0.055; vehicle recall
0.410, 1.98, 0.732, 0.26 (negative images with any record 0.195, effective 0.060). All classes that fire in
stock still fire; vehicle class 0 now also lands on buses, trains and airplanes.
