# EXPEED 7 Models & Benchmarks

**English** · [简体中文](README.zh-CN.md)

A standalone repository of **EXPEED 7 baseline subject-detection weights**, **optimized drop-in and newly trained high-resolution models**, and **held-out benchmark data and charts**.

## Key Highlights

- **Zero-Latency Full-Suite Detector Upgrades**: Covers all 5 primary EXPEED 7 IPU subject detectors (People `700`, Animal `740`, Bird `744 v2 / v3`, Vehicle `750`, Airplane `754`) plus both NeuPro-S Auto-mode detectors (Animal `QDATA_ANI`, Vehicle `QDATA_VEH`) with **`0.0 ms` latency overhead**.
- **Major Gains on Hard Real-World Scenarios**: Targets **distant small targets (`<64px`)**, **low-light / high-ISO**, **defocus / motion blur**, and **clutter / background false positives**:
  - `PCNNP744_V3` reduces non-bird false positives by **14.5×** (`59.0% → 94.5%` zero-FP clean frames);
  - `PCNNP754` improves low-light airplane mAP by **+21.8 pp** and cockpit AP from `0.513 → 0.649`;
  - `QDATA_ANI` and `QDATA_VEH` boost small-target F1 by **3.46×** and **16.1×** while eliminating **6,973 stock INT16 overflow wrap-arounds** (`4,444 + 2,529 → 0`).
- **5 New High-Resolution Refiners & Face Recognition Models**:
  - **`BIRDNP.BIN`**: `96×64` sub-pixel bird eye refiner + twig hard-negative filter (`495 µs` NPU / `< 1.0 ms` total), reducing small-bird median eye error from `6.50 px` to **`2.40 px`** (2.71× drop) and raising `744 v3` non-bird clean frames to **`96.0%`**.
  - **`FACENP.BIN` & `FACENP_V2.BIN`**: `96×64` NeuPro-S VIP Face Re-ID achieving **`95.52% / 95.62%`** 10-fold LFW accuracy; `v2` adds a `96×64` 5-point eye refiner with **zero extra NPU overhead**, cutting drift eye error by **`-20.0%`** and halving the >10% failure rate (`46.7% → 22.6%`).
  - **`LAND5MDL.BIN` & `FACEMDL_A1A.BIN`**: Ultra-lightweight ARM64 INT8 5-point aligner (`0.32 MMACs`) and all-mode CPU Face Re-ID fallback (`92.03%` LFW).

---

## Repository Layout

```text
expeed7-models/
├── e7_weights/                        # 7 EXPEED 7 baseline stock models
│   ├── ipu/                           # 5 primary IPU subject detectors (FP16)
│   │   ├── pcnnp_700_people.bin
│   │   ├── pcnnp_740_animal.bin
│   │   ├── pcnnp_744_bird.bin
│   │   ├── pcnnp_750_vehicle.bin
│   │   └── pcnnp_754_airplane.bin
│   └── neupro_s/                      # 2 Auto-mode NeuPro-S detectors (INT16)
│       ├── qdata_animal.bin
│       └── qdata_vehicle.bin
├── optimized_models/                  # 13 optimized & newly trained models
│   ├── ipu/                           # 6 upgraded IPU models (including 744 v2/v3 profiles)
│   │   ├── PCNNP700.BIN
│   │   ├── PCNNP740.BIN
│   │   ├── PCNNP744_V2.BIN            # High-Recall profile
│   │   ├── PCNNP744_V3.BIN            # Ultra-Low-FP profile
│   │   ├── PCNNP744_V3_CAL.BIN        # v3 calibrated to the camera's score threshold
│   │   ├── PCNNP750.BIN
│   │   ├── PCNNP750_CAL.BIN           # calibrated to the camera's 950 threshold
│   │   └── PCNNP754.BIN
│   ├── neupro_s/                      # 2 upgraded Auto detectors + 3 new high-res models
│   │   ├── QDATA_ANI.BIN
│   │   ├── QDATA_ANI_CAL.BIN          # calibrated to the Auto-mode threshold
│   │   ├── QDATA_VEH.BIN
│   │   ├── QDATA_VEH_CAL.BIN          # calibrated to the Auto-mode threshold
│   │   ├── BIRDNP.BIN
│   │   ├── FACENP.BIN
│   │   └── FACENP_V2.BIN
│   └── arm64/                         # 2 lightweight ARM64 INT8 auxiliary/fallback models
│       ├── LAND5MDL.BIN
│       └── FACEMDL_A1A.BIN
├── benchmarks/                        # Structured JSON reports & charts
│   ├── benchmark_summary.json
│   ├── ipu_pcnnp_benchmark.json
│   ├── neupro_s_detector_benchmark.json
│   ├── wave2_refiners_benchmark.json
│   ├── face_reid_benchmark.json
│   ├── charts/
│   │   ├── ipu_5models_benchmark.png
│   │   ├── neupro_s_detectors_and_birdnp.png
│   │   └── face_reid_and_eye_benchmark.png
│   └── visuals/                       # 6 side-by-side visual comparisons (EN *_en.png + ZH *.png)
│       ├── cmp_01_bird_744_birdnp_en.png
│       ├── cmp_02_airplane_754_en.png
│       ├── cmp_03_people_700_en.png
│       ├── cmp_04_animal_740_en.png
│       ├── cmp_05_vehicle_750_en.png
│       └── cmp_06_facenp_v2_vip_eyes_en.png
├── MANIFEST.json                      # Machine-readable model catalog
└── SHA256SUMS.txt                     # SHA-256 checksums for all files
```

---

## 1. EXPEED 7 Stock Model Inventory

### 1.1 Baseline Stock Weights (7 Models)

| Model | Path | Engine | Input | Precision | Size | Detection Targets |
|---|---|---|---|---|---:|---|
| **PCNNP 700** | `e7_weights/ipu/pcnnp_700_people.bin` | EXPEED 7 IPU | `384×256 RGB` | FP16 | `1,301,216 B` | People (Body / Head / Face) |
| **PCNNP 740** | `e7_weights/ipu/pcnnp_740_animal.bin` | EXPEED 7 IPU | `384×256 RGB` | FP16 | `1,165,824 B` | Animal (Body / Head / Eye) |
| **PCNNP 744** | `e7_weights/ipu/pcnnp_744_bird.bin` | EXPEED 7 IPU | `384×256 RGB` | FP16 | `1,543,904 B` | Bird (Body / Head / Eye) |
| **PCNNP 750** | `e7_weights/ipu/pcnnp_750_vehicle.bin` | EXPEED 7 IPU | `384×256 RGB` | FP16 | `1,130,288 B` | Vehicle (Body / FrontCab / Rider Helmet) |
| **PCNNP 754** | `e7_weights/ipu/pcnnp_754_airplane.bin` | EXPEED 7 IPU | `384×256 RGB` | FP16 | `1,540,736 B` | Airplane (Fuselage / Nose / Cockpit) |
| **QData Animal** | `e7_weights/neupro_s/qdata_animal.bin` | EXPEED 7 NeuPro-S | `384×256 YUV` | INT16 | `1,083,248 B` | Auto-Mode Animal & Bird Detection (30ch) |
| **QData Vehicle** | `e7_weights/neupro_s/qdata_vehicle.bin` | EXPEED 7 NeuPro-S | `384×256 YUV` | INT16 | `1,042,864 B` | Auto-Mode Vehicle Detection (26ch) |

### 1.2 Other Unmodified Auxiliary Models (4 Models)

| Model | Approx. Size | Status | Notes |
|---|---:|---|---|
| **PCNNP 770** | `~1.84 MB` | **Skipped (Zero Benefit)** | Inactive during standard camera operation (zero active inference calls); retraining brings no practical benefit. |
| **PCNNP 720** | `~249 KB` | **Skipped (Minimal ROI)** | Coarse 12-bin (`30°` step) `32×32` face roll-angle classifier. Stock accuracy is already robust, it is not a portrait AF bottleneck, and fixed `30°` discrete bins cap retraining gain. |
| **PCNNP 760** | `~811 KB` | **Deferred (Auto Routing Only)** | Performs global 7-class subject voting strictly in **Auto** mode; unused whenever a dedicated subject mode (People/Bird/Animal/Vehicle/Airplane) is selected. Deferred unless Auto-mode cross-class confusion becomes frequent. |
| **PCNNP 710** | `~132 KB` | **Deferred (Superseded by `96×64`)** | Stage-2 `32×32` human eye heatmap model with a hard resolution ceiling (`2–4 px` per eye at medium/long distance). Core pain points are already covered by **`PCNNP700.BIN`** (tighter upstream face framing and low-light/small-face recall) plus **`FACENP_V2.BIN`** (`96×64` high-res 5-point eye refinement with **6× pixel area**, zero extra NPU cost, **`-20.0%`** drift eye NME, and >10% failure rate halved from `46.7%` to `22.6%`). Deferred unless close-up reflections/eyelashes in non-NPU-assisted modes (e.g. video) later require dedicated tuning. |

---

## 2. Optimized & New Models Summary (13 Models)

| Category | Model | Path | Engine / Precision | Input | Size | Role & Highlights |
|---|---|---|---|---|---:|---|
| **IPU Upgrade** | **PCNNP 700 Opt** | `optimized_models/ipu/PCNNP700.BIN` | IPU / FP16 | `384×256` | `1,301,036 B` | People: +6.0 pp Low-Light, 2.6× Small-Target, -17.3% FP |
| **IPU Upgrade** | **PCNNP 740 Opt** | `optimized_models/ipu/PCNNP740.BIN` | IPU / FP16 | `384×256` | `1,165,700 B` | Animal: +8.4 pp Clean, +15.5 pp Low-Light, 9.2× Small, 2.1× Lower FP |
| **IPU Upgrade** | **PCNNP 744 v2** | `optimized_models/ipu/PCNNP744_V2.BIN` | IPU / FP16 | `384×256` | `1,543,790 B` | Bird (**High Recall**): CUB-5 Body AP `0.869`, Eye30 `0.593` |
| **IPU Upgrade** | **PCNNP 744 v3** | `optimized_models/ipu/PCNNP744_V3.BIN` | IPU / FP16 | `384×256` | `1,543,790 B` | Bird (**Ultra-Low FP**): 94.5% Clean Frames, **14.5× Lower FP**, Wild Prec `0.830` |
| **IPU Upgrade** | **PCNNP 750 Opt** | `optimized_models/ipu/PCNNP750.BIN` | IPU / FP16 | `384×256` | `1,130,174 B` | Vehicle: +12.1 pp Low-Light FrontCab, 2.9× Small, Blur/Occl Rider Helmet `0 → 0.071 / 0.056` |
| **IPU Upgrade** | **PCNNP 754 Opt** | `optimized_models/ipu/PCNNP754.BIN` | IPU / FP16 | `384×256` | `1,540,614 B` | Airplane: +9.4 pp Clean, +21.8 pp Low-Light, 27× Small, Cockpit `0.513 → 0.649` |
| **NeuPro-S Upgrade** | **QData Animal Opt** | `optimized_models/neupro_s/QDATA_ANI.BIN` | NeuPro-S / INT16 | `384×256` | `1,083,248 B` | Auto Animal: 3.46× Small F1, 27.9× Low-Light F1, 81.3% Bird Eye Recall, 0 Wraps |
| **NeuPro-S Upgrade** | **QData Vehicle Opt** | `optimized_models/neupro_s/QDATA_VEH.BIN` | NeuPro-S / INT16 | `384×256` | `1,042,864 B` | Auto Vehicle: 1.82× Clean F1, 16.1× Small F1, 40.1× Low-Light F1, 0 Wraps |
| **NeuPro-S New** | **BIRDNP** | `optimized_models/neupro_s/BIRDNP.BIN` | NeuPro-S / INT16 | `96×64` | `556,032 B` | High-Res Bird Eye Sub-Pixel Refiner + Twig Hard-Negative Filter (`495 µs` NPU) |
| **NeuPro-S New** | **FACENP v1** | `optimized_models/neupro_s/FACENP.BIN` | NeuPro-S / INT16 | `96×64` | `849,088 B` | High-Accuracy VIP Face Re-ID (`95.52%` LFW 10-Fold, `94.77%` Hard-Pose) |
| **NeuPro-S New** | **FACENP v2** | `optimized_models/neupro_s/FACENP_V2.BIN` | NeuPro-S / INT16 | `96×64` | `853,952 B` | Dual VIP Face Re-ID (`95.62%` LFW) + `96×64` 5-Pt Eye Refiner (Zero Extra NPU Ops) |
| **ARM64 New** | **LAND5MDL** | `optimized_models/arm64/LAND5MDL.BIN` | ARM64 / INT8 | `48×48` | `29,984 B` | Ultra-Lightweight 5-Point Facial Landmark Aligner (`0.32 MMACs`) |
| **ARM64 New** | **FACEMDL A1a** | `optimized_models/arm64/FACEMDL_A1A.BIN` | ARM64 / INT8 | `64×64` | `106,592 B` | All-Mode CPU Face Re-ID Fallback (`92.03%` LFW, `2.98 MMACs`) |

### Profile Selection Guide
- **Bird Detection (`PCNNP744_V2` vs `PCNNP744_V3`)**: Use **`PCNNP744_V3.BIN`** for dense foliage, twigs, reeds, and high-contrast backgrounds (`94.5%` zero-FP clean frames; `96.0%` with `BIRDNP.BIN`); use **`PCNNP744_V2.BIN`** for open skies and maximum long-range small-bird recall (`0.620` `<64px` Body AP; `52.5%` eye recall and `2.40 px` median error with `BIRDNP.BIN`).
- **Face Recognition (`FACENP_V2` vs `FACENP` vs `FACEMDL_A1A`)**: Use **`FACENP_V2.BIN`** by default (top clean Re-ID plus `96×64` eye refinement at zero extra NPU cost); use **`FACENP.BIN`** when v1 compatibility is required; use **`FACEMDL_A1A.BIN` + `LAND5MDL.BIN`** for CPU-only / all-mode coverage.

### Host-Threshold Calibrated Profiles (`*_CAL.BIN`, 4 files)

Four alternative files, contributed in addition to the 13 models above. Each is one of the optimized models with only its output "presence" biases shifted, so that its scores sit correctly against the fixed score thresholds the camera body applies after the detector (800 in Birds mode, 950 for unmatched subjects in Auto mode). No retraining, same size, same latency. All numbers are offline, from [`measurement/`](measurement/README.md); none has been tested on a camera yet.

| File | Derived from | Change | Found / empty frames clean, good light | Same, 3 stops under |
|---|---|---|---|---|
| `optimized_models/ipu/PCNNP744_V3_CAL.BIN` | `PCNNP744_V3.BIN` | presence bias `+0.75, +0.25` (fine map: eye, head sizes), `+0.25, 0, 0` (coarse map: body sizes) | body `94.2%`, eye `92.8%`, clean `96.0%` (v3: `92.4` / `90.3` / `99.2`; v2: `93.5` / `92.0` / `95.2`) | body `84.6%`, eye `72.9%`, clean `94.2%` (v3: `78.6` / `60.2` / `97.5`) |
| `optimized_models/ipu/PCNNP750_CAL.BIN` | `PCNNP750.BIN` | presence bias `0, -0.5` (fine map), `0, +1.0` (coarse map) | `47.6%` / `98.2%` (opt: `42.2` / `99.0`; stock: `27.2` / `99.2`) | `23.7%` / `97.5%` (opt: `16.9` / `97.0`; stock: `0.5` / `100`) |
| `optimized_models/neupro_s/QDATA_ANI_CAL.BIN` | `QDATA_ANI.BIN` | objectness bias `+0.75, +0.75, -0.25, 0` | `42.8%` / `95.8%` (opt: `39.7` / `97.0`; stock: `52.6` / `80.8`) | `23.5%` / `89.2%` (opt: `18.8` / `95.5`; stock: `4.9` / `93.2`) |
| `optimized_models/neupro_s/QDATA_VEH_CAL.BIN` | `QDATA_VEH.BIN` | objectness bias `-0.75, -1.0, -1.0, -0.5` | `36.1%` / `98.8%` (opt: `64.2` / `80.5`; stock: `35.0` / `97.5`) | `19.9%` / `97.8%` (opt: `51.6` / `82.2`; stock: `1.6` / `99.8`) |

- **When to pick them**: `PCNNP750_CAL.BIN` for a few more vehicles found in Vehicle mode and in Auto during video (about +4.5 points averaged over five conditions for half a point more false alarms; small vehicles lose about 2 points). `PCNNP744_V3_CAL.BIN` as a single bird file between v2 and v3: v2-level body recall, the best eye rate of the three, and between v2 and v3 for quietness. While AF is active the camera lowers its Birds thresholds (body 600, whole bird 400); in that state it keeps `90%` of no-bird frames free of any box (v3 `95%`, v2 `74%`, average of five conditions), and `95%` free of a box that could start a new track (v3 `97%`, v2 `86%`). `QDATA_VEH_CAL.BIN` if Auto mode shows vehicle boxes on scenes with no vehicle. `QDATA_ANI_CAL.BIN` if Auto mode is slow to pick up animals; the gain over `QDATA_ANI.BIN` is modest (see `measurement/`).
- **Caveat**: the two `QDATA_*_CAL` results depend on the NeuPro-S leaky-ReLU slope being `1/8`, which is inferred from the stock files, not read from the processor.

---

## 3. Detailed Benchmark Results

All models were evaluated on strictly held-out unseen test sets (zero train/test overlap) at their target deployment precision (FP16 / INT16 QAT / INT8).

### 3.1 IPU Primary Subject Detectors (Stock vs Optimized)

![EXPEED 7 IPU Models Benchmark](benchmarks/charts/ipu_5models_benchmark.png)

**Summary Scorecard (Source: `benchmarks/ipu_pcnnp_benchmark.json`)**

| Model | Eval Frames | Clean / CUB-5 | Hard 4-Split Mean mAP | Small `<64px` | Low-Light High-ISO | Defocus Blur | Clutter Occl | Zero-FP Clean % | Neg FP/img | Latency Delta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **744 Bird (Stock)** | 1,315 | Body `0.076` / Head `0.453` / Eye30 `0.378` | — | Eye30 `0.006` | Eye30 `0.253` | Eye30 `0.324` | Eye30 `0.587` | `59.0%` | `0.940` | — |
| **744 Bird v2 (Recall)** | 1,315 | Body **`0.869`** / Head **`0.640`** / Eye30 **`0.593`** | — | Eye30 `0.269` (**42×**) | Eye30 **`0.587`** | Eye30 **`0.558`** | Eye30 **`0.730`** | `82.0%` | `0.220` | `0.0 ms` |
| **744 Bird v3 (Low FP)** | 1,315 | Body `0.824` / Head `0.610` / Eye30 `0.574` | — | Eye30 **`0.278`** (**43×**) | Eye30 `0.568` | Eye30 `0.524` | Eye30 `0.714` | **`94.5%`** | **`0.065`** (**14.5×↓**) | `0.0 ms` |
| **754 Airplane (Stock→Opt)** | 928 | `0.441 →` **`0.535`** | `0.168 →` **`0.280`** | `0.002 →` **`0.049`** (**27×**) | `0.116 →` **`0.334`** | `0.274 →` **`0.341`** | `0.278 →` **`0.398`** | `100.0% → 99.1%` | `0.000 → 0.009` | `0.0 ms` |
| **700 People (Stock→Opt)** | 930 | `0.288 →` **`0.289`** | `0.128 →` **`0.154`** | `0.007 →` **`0.019`** (**2.6×**) | `0.080 →` **`0.140`** | `0.185 →` **`0.205`** | `0.239 →` **`0.253`** | `92.3% →` **`93.6%`** | `0.105 →` **`0.086`** | `0.0 ms` |
| **740 Animal (Stock→Opt)** | 930 | `0.489 →` **`0.574`** | `0.145 →` **`0.257`** | `0.010 →` **`0.093`** (**9.2×**) | `0.023 →` **`0.177`** | `0.198 →` **`0.306`** | `0.350 →` **`0.450`** | `90.0% →` **`95.5%`** | `0.114 →` **`0.055`** | `0.0 ms` |
| **750 Vehicle (Stock→Opt)** | 930 | `0.161 →` **`0.173`** | `0.057 →` **`0.091`** | `0.006 →` **`0.017`** (**2.9×**) | `0.019 →` **`0.076`** | `0.105 →` **`0.151`** | `0.097 →` **`0.118`** | `98.2% → 97.3%` | `0.018 → 0.032` | `0.0 ms` |

<details>
<summary>Expand per-split & per-class IPU breakdown</summary>

**PCNNP 744 Bird Per-Split Breakdown (Body AP50 / Head AP50 / Eye AP30 / Eye AP50)**

| Split | Stock 744 | PCNNP744_V2 | PCNNP744_V3 |
|---|---:|---:|---:|
| Standard CUB Test (200) | `0.061 / 0.688 / 0.721 / 0.502` | **`0.959 / 0.839 / 0.819`** `/ 0.660` | `0.954 / 0.813 / 0.788 /` **`0.662`** |
| Small Bird `<64px` (200) | `0.053 / 0.011 / 0.006 / 0.000` | **`0.620 / 0.177`** `/ 0.269 /` **`0.085`** | `0.509 / 0.152 /` **`0.278`** `/ 0.076` |
| Low-Light High-ISO (200) | `0.093 / 0.450 / 0.253 / 0.114` | **`0.951 / 0.708 / 0.587 / 0.378`** | `0.906 / 0.670 / 0.568 / 0.359` |
| Defocus / Motion Blur (200) | `0.089 / 0.569 / 0.324 / 0.231` | **`0.897 / 0.720 / 0.558`** `/ 0.351` | `0.857 / 0.700 / 0.524 /` **`0.361`** |
| Cluttered / Occluded (200) | `0.083 / 0.546 / 0.587 / 0.415` | **`0.918 / 0.753 / 0.730 / 0.628`** | `0.892 / 0.714 / 0.714 / 0.612` |
| OOD COCO Wild Birds (114) | Body AP `0.074` / Prec `0.277` | Body AP **`0.170`** / Prec `0.681` | Body AP `0.163` / Prec **`0.830`** |

**PCNNP 754 / 700 / 740 / 750 Key Per-Class Gains (Clean & Low-Light)**

| Model | Clean Class AP (Stock → Opt) | Low-Light Class AP (Stock → Opt) |
|---|---|---|
| **754 Airplane** | Fuselage `0.329→0.413` · Nose `0.482→0.542` · **Cockpit `0.513→0.649`** | Fuselage `0.182→0.373` · Nose `0.165→0.394` · **Cockpit `0.000→0.235`** |
| **700 People** | Body `0.306→0.284` · Face `0.234→0.241` · Head `0.325→0.341` | Body `0.077→0.129` · **Face `0.053→0.111`** · **Head `0.110→0.179`** |
| **740 Animal** | **Body `0.175→0.411`** · Head `0.623→0.640` · Eye `0.670→0.670` | Body `0.007→0.056` · **Head `0.041→0.221`** · **Eye `0.020→0.255`** |
| **750 Vehicle** | Body `0.051→0.062` · FrontCab `0.383→0.383` · **Helmet `0.050→0.075`** | Body `0.002→0.023` · **FrontCab `0.056→0.176`** · **Helmet `0.000→0.029`** |

</details>

---

### 3.2 NeuPro-S Auto-Mode Detectors (Animal / Vehicle) & `BIRDNP.BIN` Cascade

![EXPEED 7 NeuPro-S Detectors and BIRDNP Benchmark](benchmarks/charts/neupro_s_detectors_and_birdnp.png)

**Auto-Mode NeuPro-S Detectors (Strictly Unseen Held-Out: 1,400 Animal / 1,349 Vehicle Images)**

| Model | Clean F1 (Det Rate) | Small `<64px` F1 (Det Rate) | Low-Light F1 (Det Rate) | Defocus Blur F1 | Clutter Occl F1 | Zero-FP Clean % (FP/img) | INT16 Wraps |
|---|---:|---:|---:|---:|---:|---:|---:|
| **QData Animal (Stock)** | `44.7%` (`61.0%`) | `12.8%` (`14.0%`) | `0.7%` (`0.7%`) | `27.1%` | `31.6%` | `87.3%` (`0.137`) | `4,444` |
| **QDATA_ANI.BIN (Opt)** | **`53.7%`** (**`70.6%`**) | **`44.4%`** (**`42.7%`**, **3.46×**) | **`19.8%`** (**`28.7%`**, **27.9×**) | **`43.4%`** | **`43.5%`** | **`95.0%`** (**`0.057`**, 2.4×↓) | **`0`** |
| **QData Vehicle (Stock)** | `19.0%` (`35.6%`) | `1.7%` (`1.3%`) | `0.5%` (`1.3%`) | `7.8%` | `12.0%` | `96.7%` (`0.033`) | `2,529` |
| **QDATA_VEH.BIN (Opt)** | **`34.6%`** (**`59.9%`**, **1.82×**) | **`27.7%`** (**`26.7%`**, **16.1×**) | **`19.3%`** (**`38.7%`**, **40.1×**) | **`24.1%`** (**3.09×**) | **`26.6%`** (**2.21×**) | **`95.3%`** (`0.047`) | **`0`** |

- **`QDATA_ANI.BIN` Bird-Eye Sub-Part Gains**: Clean CUB Bird Eye Recall `54.3% →` **`81.3%`** (+26.9 pp), Low-Light `0.0% →` **`27.4%`**, Defocus Blur `17.7% →` **`61.3%`**, Clutter/Occl `32.3% →` **`59.7%`**.

**`BIRDNP.BIN` Two-Stage `96×64` Refiner & Twig Filter (`495 µs` NPU / `< 1.0 ms` End-to-End)**
- **Standalone Metrics**: CUB vs Hard-Neg Twig Filter **ROC-AUC = `0.9749`** (`0.9458` combined with OOD wild COCO); `96×64` bird-eye median error **`2.60 px`** (NME `3.76%`, PCK@0.05 = `76.9%`, PCK@0.10 = `91.8%`), eye visibility AUC = `0.9198`.

| Stage-1 Detector | Non-Bird Clean % (Alone → +BIRDNP) | Non-Bird FP/img (Alone → +BIRDNP) | `<64px` Eye Recall (384 → +96×64) | `<64px` Eye PCK@0.05 | `<64px` Median Eye Err |
|---|---:|---:|---:|---:|---:|
| **Stock 744** | `59.0% →` **`69.5%`** | `0.940 →` **`0.595`** (36.7% vetoed) | `1.0% →` **`13.2%`** | `0.5% →` **`5.4%`** | `8.19 → 24.42 px` (2→27 dets) |
| **PCNNP744_V2** | `82.0% →` **`87.5%`** | `0.220 →` **`0.160`** (27.3% vetoed) | `35.3% →` **`52.5%`** | `19.6% →` **`43.1%`** (**2.20×**) | `6.50 →` **`2.40 px`** (**2.71×↓**) |
| **PCNNP744_V3** | `94.5% →` **`96.0%`** | `0.065 →` **`0.050`** (**18.8×↓ vs Stock**) | `33.8% →` **`45.1%`** | `20.6% →` **`36.3%`** (**1.76×**) | `6.25 →` **`2.55 px`** (**2.45×↓**) |

---

### 3.3 Face Recognition (VIP Re-ID) & `96×64` High-Res Eye Refinement

![Face Re-ID and 96x64 Eye Refinement Benchmark](benchmarks/charts/face_reid_and_eye_benchmark.png)

**Official LFW 6,000-Pair 10-Fold Cross-Validation (Source: `benchmarks/face_reid_benchmark.json`)**

| Model | Engine / Size | LFW Clean (6,000p) | BBox Drift (6,000p) | Low-Res Defocus (6,000p) | Hard Pose (1,053p) | Hard Pose + Drift (1,053p) |
|---|---|---:|---:|---:|---:|---:|
| **Stock (No Identity Engine)** | — | `50.00%` | `50.00%` | `50.00%` | `50.00%` | `50.00%` |
| **FACEMDL_A1A.BIN** | ARM64 INT8 (`107 KB`) | `92.03%` | `90.65%` | `90.80%` | `91.54%` | `89.08%` |
| **FACENP.BIN (v1)** | NeuPro-S INT16 (`849 KB`) | `95.52%` (`AUC 0.9869`) | `94.87%` | `94.50%` | **`94.77%`** | **`93.45%`** |
| **FACENP_V2.BIN (v2)** | NeuPro-S INT16 (`854 KB`) | **`95.62%`** (`AUC 0.9870`) | **`94.98%`** | **`94.80%`** | `94.39%` | `93.25%` |

**`FACENP_V2.BIN` `96×64` 5-Point Eye Refinement vs `48×48` Aligner (7,701 Faces, Zero Extra NPU Ops)**

| Condition | 48×48 Eye NME | **96×64 FACENP_V2 Eye NME** | 48×48 5-Pt NME | **96×64 FACENP_V2 5-Pt NME** | 48×48 5-Pt Fail >10% | **96×64 Fail >10%** |
|---|---:|---:|---:|---:|---:|---:|
| **LFW Clean** | `7.98%` | **`7.69%`** | `9.39%` | **`8.54%`** | `31.1%` | **`22.0%`** |
| **BBox Drift** | `10.32%` | **`8.26%`** (**-20.0%**) | `11.98%` | **`9.02%`** (**-24.7%**) | `46.7%` | **`22.6%`** (**Halved**) |
| **Low-Res Defocus** | `9.12%` | **`7.48%`** (**-18.0%**) | `10.62%` | **`8.34%`** (**-21.5%**) | `40.7%` | **`19.6%`** (**Halved**) |

> Quantization Fidelity: Zero INT32 overflows and zero INT16 wrap-arounds across `53,941` evaluated faces (`30,838` for `FACENP.BIN` + `23,103` for `FACENP_V2.BIN`), with FP32-vs-INT16 mean cosine similarity of **`0.9963`**.

---

## 4. Side-by-Side Visual Comparisons (Stock vs Optimized)

All 6 visual comparison sheets below were rendered directly on strictly held-out unseen test images and real multi-person scenes, illustrating qualitative differences across **standard detection, distant small targets (`<64px`), low-light / high-ISO, blur & occlusion, hard-negative false-positive rejection, VIP multi-face locking, and `96×64` high-resolution eye refinement**.

| # | Model / Suite | Key Comparison Dimensions | Visual Contrast Highlights | Full Unseen Test-Set Gains |
|---|---|---|---|---|
| 1 | **Bird `PCNNP 744` (`v2`/`v3`) + `BIRDNP 96×64`** | Standard / `<64px` small bird / low-light / non-bird hard negative | Stock misses body & small bird and fires 5 false boxes on a fish → `v2`/`v3` lock body+head+eye cleanly; `v3`+`BIRDNP` achieves zero FP and refines small-bird eye error from `15.0 → 2.1 px` | Small-bird eye recall **`1.0% → 52.5%`**; negative FP **`0.94 → 0.05` / img (18.8×↓)** |
| 2 | **Airplane `PCNNP 754`** | Standard / `<64px` small plane / low-light / heavy occlusion | Stock misses cockpit and outputs `0 boxes` on small, dark, and occluded scenes → Opt locks fuselage, nose, and cockpit across all four | Clean mAP **`44.1% → 53.5%`**; `<64px` **27×**; low-light **`+21.8 pp`** |
| 3 | **People `PCNNP 700`** | `<64px` distant person / dark dining room / clutter / wildlife negative | Stock outputs `0 boxes` on small/dark/cluttered people and falsely labels a wildebeest as a torso → Opt detects all scenes with `0 FP` on negatives | `<64px` **2.6×**; low-light **`+6.0 pp`**; non-people FP **`-17.3%`** |
| 4 | **Animal `PCNNP 740`** | Standard eye lock / `<64px` small animal / dark dog+cat / skateboarder negative | Stock misses dark pets (`0 boxes`) and fires 2 false boxes on a skateboarder → Opt locks both left/right eyes with exact polarity in darkness and outputs `0 FP` on negatives | Clean mAP **`48.9% → 57.4%`**; `<64px` **9.2×**; low-light eye **`2.0% → 25.5%` (12.7×)**; FP **2.08×↓** |
| 5 | **Vehicle `PCNNP 750`** | `<64px` distant vehicle / dark freight train / motion-blurred cyclist / equestrian negative | Stock misses small vehicle, dark locomotive, and cyclist helmet while falsely triggering on an equestrian helmet → Opt locks the true cyclist helmet and rejects the equestrian negative | `<64px` **2.9×**; low-light FrontCab **`+12.1 pp`**; blur/occl helmet **`0.0% → 7.1%`** |
| 6 | **Face `FACENP_V2` (Dual Head)** | Multi-person VIP target lock + `96×64` tilted-face eye refinement | Stock repeatedly locks bystanders in group shots and `48×48` landmarks drift outside eye sockets → `FACENP_V2` locks VIP **`4/4`** and slashes tilted-face eye NME from **`22%–36% → 1.4%–4.8%`** | LFW **`95.62%`** (drift **`94.98%`**); drift eye error **`-20.0%`**, failure rate **`46.7% → 22.6%`** |

### 4.1 Bird `PCNNP 744` (Stock vs `v2` vs `v3`) + `BIRDNP 96×64`
- **Standard Unseen Bird**: Stock misclassifies a left-side branch as a bird body and misses head/eye; `v2`/`v3` remove the false branch box and lock `Body + Head + L-Eye`.
- **Distant Small Bird (`<64px`) + `BIRDNP 96×64`**: Stock misses completely (`0 boxes`); after `v2`/`v3` detect the tiny bird, column 4 shows `BIRDNP 96×64` pulling the coarse eye point (orange circle, `15.0 px` off) onto the true pupil (green dot matching white `+`, error reduced to **`2.1 px`**).
- **Low-Light High-ISO**: Stock is completely blind (`0 boxes`); `v2`/`v3` + `BIRDNP` cleanly lock body, head, and left eye.
- **Non-Bird Hard Negative (Held Fish)**: Stock fires **5 false bird boxes** on the fish body and eye; `v2` drops to 2 boxes, **`PCNNP744_V3` eliminates all false positives (`0 FP`)**, and `BIRDNP 96×64` independently vetoes Stock's top-scoring false eye box.

![PCNNP 744 and BIRDNP 96x64 Visual Comparison](benchmarks/visuals/cmp_01_bird_744_birdnp_en.png)

### 4.2 Airplane `PCNNP 754` (Stock vs Opt)
- **Standard Clear Aircraft**: Stock detects only `Fuselage + Nose` and misses `Cockpit`; Opt adds `Cockpit 990` (dataset cockpit AP `51.3% → 64.9%`).
- **Small `<64px` Aircraft / Extreme Low-Light / Heavy Occlusion**: Stock drops to `0 boxes` across all three hard cases, while Opt consistently locks the distant fuselage, the complete fuselage+nose+cockpit set in extreme darkness, and the heavily occluded fuselage+cockpit.

![PCNNP 754 Airplane Visual Comparison](benchmarks/visuals/cmp_02_airplane_754_en.png)

### 4.3 People `PCNNP 700` (Stock vs Opt)
- **Distant Small Person / Dark Restaurant / Smoke-Occluded Crowd**: Stock outputs `0 boxes` in all three scenes; Opt detects `Head 948 + Face 907` on the distant subject and `8 boxes` (multiple faces, heads, and bodies) in the dimly lit restaurant.
- **Non-People Hard Negative (Wildebeest & Zebras)**: Stock falsely flags a wildebeest as `FP:Body 855`; Opt outputs a clean `0 FP` frame.

![PCNNP 700 People Visual Comparison](benchmarks/visuals/cmp_03_people_700_en.png)

### 4.4 Animal `PCNNP 740` (Stock vs Opt)
- **Standard Woodland Subject**: Stock only detects a partial body and misses head/eye; Opt cleanly outputs `Body 993 + Head 952 + R-Eye 994`.
- **Small `<64px` Animal & Dark Dog/Cat**: Stock outputs `0 boxes` in both scenes; Opt detects the distant dog on a snowy slope and locks the dog's head plus **both eyes with exact L/R polarity (`R-Eye 956` + `L-Eye 974`)** in heavy low-light noise.
- **Non-Animal Hard Negative (Skateboarder)**: Stock misclassifies the skateboarder as `FP:Animal 990 + FP:Head 943`; Opt outputs `0 FP`.

![PCNNP 740 Animal Visual Comparison](benchmarks/visuals/cmp_04_animal_740_en.png)

### 4.5 Vehicle `PCNNP 750` (Stock vs Opt)
- **Small `<64px` Vehicle & Dark Freight Locomotive**: Stock misses both (`0 boxes`); Opt detects the distant vehicle (`Car 995`) and the dark yellow locomotive cab (`FrontCab 996`).
- **Motion-Blurred Cyclist**: Stock outputs `0 boxes`; Opt locks `Helmet 998` (blur/occl helmet AP `0.0% → 7.1%`).
- **Non-Vehicle Hard Negative (Equestrian Jumping)**: Stock falsely labels the horse rider's helmet as `FP:Helmet 999`; Opt recognizes the non-vehicle scene and produces `0 FP`.

![PCNNP 750 Vehicle Visual Comparison](benchmarks/visuals/cmp_05_vehicle_750_en.png)

### 4.6 Face `FACENP_V2`: Multi-Person VIP Lock + `96×64` High-Res Eye Refinement
- **Comparison A (Multi-Person VIP Locking)**: Across a 6-person group photo, angled crowd, formal multi-subject portrait, and **`69px` low-res defocus**, Stock lacks identity awareness and repeatedly locks bystanders (orange boxes), whereas `FACENP_V2` locks the enrolled VIP **`4/4`** (green boxes) with decisive `+0.360 ~ +0.520` cosine margins and simultaneous eye localization (cyan dots).
- **Comparison B (Large Roll / Drifted-Box 5-Point Eye Refinement)**: Across 4 real LFW faces with `-10° ~ +13°` roll and box drift, `48×48 LAND5MDL` (orange circles) drifts outside the eye sockets (`22.1% ~ 36.2%` eye NME), while `96×64 FACENP_V2` (green circles, zero extra NPU ops) snaps accurately onto the white `+` ground-truth pupils (`1.4% ~ 4.8%` eye NME).

![FACENP_V2 VIP Lock and 96x64 Eye Refinement Comparison](benchmarks/visuals/cmp_06_facenp_v2_vip_eyes_en.png)

---

## 5. Checksum Verification

```bash
shasum -a 256 -c SHA256SUMS.txt
```
