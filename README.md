# EXPEED 7 Models & Benchmarks

**English** · [简体中文](README.zh-CN.md)

A standalone repository of **EXPEED 7 baseline subject-detection weights**, **optimized drop-in and newly trained high-resolution models**, and **held-out benchmark data and charts**.

[Community subject library](subjects/README.md) · [Camera compatibility](subjects/MATRIX.md) · [Submit a subject](subjects/CONTRIBUTING.md)

The first SDK preview supports offline validation and experimental ZSP2 staging. Check the matrix for evidence by camera and firmware.

## Key Highlights

- **Zero-Latency Full-Suite Detector Upgrades**: Covers all 5 primary EXPEED 7 IPU subject detectors (People `700`, Animal `740`, Bird `744 v2 / v3 / v4`, Vehicle `750`, Airplane `754`) plus both NeuPro-S Auto-mode detectors (Animal `QDATA_ANI / v2`, Vehicle `QDATA_VEH / v2`) with **`0.0 ms` latency overhead**.
- **Major Gains on Hard Real-World Scenarios**: Targets **distant small targets (`<64px`)**, **low-light / high-ISO**, **defocus / motion blur**, **frontal/tucked/dark bird poses**, **Auto-mode aircraft tracking**, and **clutter / cross-class false positives**:
  - `PCNNP744_V4` (Pose-Balanced Bird) delivers **#1 overall Eye AP30 (`0.5934`)**, **#1 Frontal Dual-Eye (`44.0%`, +7.8 pp vs v3)**, **#1 Tucked-Neck Head (`59.1%`, +10.6 pp vs v3)**, and **#1 Dark Corvid/Dove Eye (`79.7%`)** while keeping `91.0%` standalone / `92.5%` (`+BIRDNP`) non-bird clean frames (`11.1×` lower FP than stock);
  - `PCNNP744_V3` reduces non-bird false positives by **14.5×** (`59.0% → 94.5%` zero-FP clean frames);
  - `PCNNP754` improves low-light airplane mAP by **+21.8 pp** and cockpit AP from `0.513 → 0.649`;
  - `QDATA_VEH_V2` + `QDATA_ANI_V2` boost **Auto-mode end-to-end airplane lock rate** across 497 unseen aircraft frames from `38.8%` (Stock) → `54.9%` (v1) → **`71.8%` (v2)** — and **13.8× over Stock / 2.24× over v1** on distant `<64px` banked sky jets (`4.0% → 24.5% → 55.0%`) by combining FGVC-Aircraft + `PCNNP754` Nose/Cockpit distillation with **7.75× lower small-jet-as-bird hijack** in `QDATA_ANI_V2` (`62 → 8` bird FP boxes) and **0 INT16 wrap-arounds** (`6,973 → 0`).
- **20 New High-Resolution Refiners, Core 2 HD Sub-NPU Detectors & Re-ID Models (42 Optimized Models Total)**:
  - **IPU Bird Search & Large-NPU Fleet**: Adds **`PCNNP744_RADAR1.BIN`** (surgical BA2-safe calibration of **`PCNNP744_TRUNK1.BIN`** — `0` danger logits across `113.2M` FP16 head logits / `9,749` frames, `0-diff` hardware parity, `235/355` small-bird Top-1, `50/103` tiny `12–32px` Top-1, `0` dead-branch solo false eyes), **`PCNNP744_V5_1.BIN`** (hard-negative refined `v5.1`), **`PCNNP744_V5_384.BIN`** (HD-KD), and cold-boot `3.57 MiB` **`PCNNP744_LARGE_V4.BIN` / `PCNNP744_LARGE_V5_384.BIN`**.
  - **Core 2 Slot 36 HD Sub-NPU Fleet (`optimized_models/core2_hd/`)**: Adds **`BIRD_C2_V5_BC2U.BIN`**, **`BIRD_C2_V6_BC2U.BIN`** (`15.5 ms` / `27.9 FPS` silicon-verified), **`BIRD_V4L_576_V1.BIN`** (`1.10 MiB`, `576×384` lightweight HD), **`FACE_C2_384_V2.BIN`** (Photo + Video People Zoom HD, `99.4% / 98.3%` clean on `3,345` negatives), **`M1U384.BIN`**, **`M1U480_V3.BIN`** (`480×320` 56ch Auto-Area HD), and **`V4L_AUTO_576_V1.BIN`** (`1.10 MiB`, `576×384` Auto HD) — all strictly `pcs <= 16` with `0` INT16 wrap-arounds.
  - **`BIRDNP.BIN` (`96×64`) & `BIRDNP_V2.BIN` (`96×96`)**: Sub-pixel bird eye refiner + twig hard-negative filter (`495 µs` NPU / `< 1.0 ms` total for v1), reducing small-bird median eye error from `6.50 px` to **`2.40 px`** (2.71× drop) and raising `744 v3` non-bird clean frames to **`96.0%`**; `v2` upgrades to a dual-scale `96×96` zero-template architecture (`736/736` channels strictly `pcs <= 16`, `0` INT16 wrap-arounds).
  - **`FACENP.BIN` (`v1`), `FACENP_V2.BIN` (`v2`, `96×64`), `FACENP_V3_PCS16.BIN` (`v3`, `96×96` 128-D) & `FACENP_V4.BIN` (`v4`, Degradation Specialist)**: NeuPro-S VIP Face Re-ID + 5-point eye refiner. `v3`/`v4` enforce 100% `pcs <= 16` silicon compliance (`736/736` channels, `0` wraps, `0` overflows) and `0-LSB` NEON parity.
  - **ARM64 NEON Auxiliary & Body Re-ID Fleet**: **`BODYMDL_V1_COMPACT89K.BIN`** (`89.6 KiB`, `~6.7 ms` NEON Slot-3-resident `48×96 → 64-D` Torso Re-ID, live `cos = 0.9954`) + **`BODYMDL_V1_STD142K.BIN`** (`142 KiB`), plus degradation-hardened **`LAND5MDL_V2.BIN`** & **`FACEMDL_A1A_V2.BIN`** alongside v1 (`LAND5MDL.BIN`, `FACEMDL_A1A.BIN`).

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
├── optimized_models/                  # 38 core optimized/new models + 4 host-threshold calibrated profiles (42 total)
│   ├── ipu/                           # 16 upgraded IPU models (700/740/744 fleet/750/754 + Large-744 cold-boot)
│   │   ├── PCNNP700.BIN
│   │   ├── PCNNP740.BIN
│   │   ├── PCNNP744_V2.BIN            # High-Recall profile
│   │   ├── PCNNP744_V3.BIN            # Ultra-Low-FP profile
│   │   ├── PCNNP744_V3_CAL.BIN        # v3 calibrated per box size for idle & AF-active host thresholds (PR #3/#4)
│   │   ├── PCNNP744_V4.BIN            # Pose-Balanced profile (Recommended standalone default)
│   │   ├── PCNNP744_V5_384.BIN        # HD-KD 384×256 hot-swap profile
│   │   ├── PCNNP744_V5_1.BIN          # Hard-negative refined v5.1 profile
│   │   ├── PCNNP744_TRUNK1.BIN        # Raw high-recall small-bird search backbone (pre-BA2 calibration)
│   │   ├── PCNNP744_RADAR1.BIN        # BA2-safe surgical calibration of TRUNK1 (Recommended dual-NPU radar -> PCNNP74R.BIN)
│   │   ├── PCNNP744_LARGE_V4.BIN      # Expanded 3.57 MiB cold-boot Large-744 v4 Model Soup
│   │   ├── PCNNP744_LARGE_V5_384.BIN  # Expanded 3.57 MiB cold-boot Large-744 v5 HD-KD
│   │   ├── BIRDFIND.BIN               # Finder of bird-af, goes with core2_hd/BIRDEXAM.BIN
│   │   ├── PCNNP750.BIN
│   │   ├── PCNNP750_CAL.BIN           # 750 calibrated to the camera's 950 host threshold (PR #4)
│   │   └── PCNNP754.BIN
│   ├── core2_hd/                      # 7 Core 2 Slot 36 HD Sub-NPU detectors (INT16 QAT, pcs<=16) + BIRDEXAM (Slot 35)
│   │   ├── BIRD_C2_V5_BC2U.BIN        # 384×256 Bird Core 2 Verifier v5 (BC2U -> BIRD_C2.BIN)
│   │   ├── BIRD_C2_V6_BC2U.BIN        # 384×256 Bird Core 2 Verifier v6 (15.5 ms silicon-verified -> BIRD_C2.BIN)
│   │   ├── BIRD_V4L_576_V1.BIN        # 576×384 Lightweight Bird Core 2 HD (1.10 MiB, 27.6 ms -> BIRD_C2.BIN)
│   │   ├── BIRDEXAM.BIN               # Examiner of bird-af (Slot 35), goes with ipu/BIRDFIND.BIN
│   │   ├── FACE_C2_384_V2.BIN         # 384×256 Photo + Video People/Face Zoom Core 2 v2 (-> FACE_C2.BIN)
│   │   ├── M1U384.BIN                 # 384×256 Unified Auto-Area Sub-NPU (56ch, M1U3)
│   │   ├── M1U480_V3.BIN              # 480×320 Unified Auto-Area HD Sub-NPU v3 (56ch, M1U3 -> M1U480.BIN)
│   │   └── V4L_AUTO_576_V1.BIN        # 576×384 Lightweight Auto-Area HD Sub-NPU (1.10 MiB, 56ch)
│   ├── neupro_s/                      # 6 Auto detector profiles (v1 / v1_cal / v2) + 6 Slot 35 high-res models
│   │   ├── QDATA_ANI.BIN              # Auto Animal v1
│   │   ├── QDATA_ANI_CAL.BIN          # Auto Animal v1 calibrated for 950 Auto & 900/800 Animal thresholds (PR #3/#4)
│   │   ├── QDATA_ANI_V2.BIN           # Auto Animal v2 (Anti-Plane-as-Bird Hijack, Recommended)
│   │   ├── QDATA_VEH.BIN              # Auto Vehicle v1
│   │   ├── QDATA_VEH_CAL.BIN          # Auto Vehicle v1 calibrated to 950 Auto host threshold (PR #3)
│   │   ├── QDATA_VEH_V2.BIN           # Auto Vehicle v2 (FGVC+754 Auto-Airplane, Recommended)
│   │   ├── BIRDNP.BIN                 # 96×64 Bird Eye Refiner v1
│   │   ├── BIRDNP_V2.BIN              # 96×96 Dual-Scale Bird Eye Refiner v2 (pcs<=16)
│   │   ├── FACENP.BIN                 # 96×64 VIP Face Re-ID v1
│   │   ├── FACENP_V2.BIN              # 96×64 VIP Face Re-ID + 5-Pt Eye Refiner v2
│   │   ├── FACENP_V3_PCS16.BIN        # 96×96 128-D VIP Face Re-ID + 5-Pt Eye Refiner v3 (pcs<=16)
│   │   └── FACENP_V4.BIN              # 96×96 128-D Degradation-Hardened VIP Face Re-ID + Eye Refiner v4 (pcs<=16)
│   └── arm64/                         # 6 lightweight ARM64 INT8 auxiliary/Re-ID models
│       ├── BODYMDL_V1_COMPACT89K.BIN  # 48×96 -> 64-D Torso Re-ID (89.6 KiB, Slot-3 resident -> BODYNP.BIN)
│       ├── BODYMDL_V1_STD142K.BIN     # 48×96 -> 64-D Torso Re-ID Standard Variant (142 KiB)
│       ├── LAND5MDL.BIN               # 48×48 5-Pt Facial Landmark Aligner v1
│       ├── LAND5MDL_V2.BIN            # 48×48 Degradation-Hardened 5-Pt Facial Landmark Aligner v2
│       ├── FACEMDL_A1A.BIN            # 64×64 CPU Face Re-ID Fallback v1
│       └── FACEMDL_A1A_V2.BIN         # 64×64 Degradation-Hardened CPU Face Re-ID & Firewall v2
├── benchmarks/                        # Structured JSON reports & charts
│   ├── benchmark_summary.json
│   ├── ipu_pcnnp_benchmark.json
│   ├── bird744_pose_benchmark.json
│   ├── neupro_s_detector_benchmark.json
│   ├── neupro_s_auto_airplane_v2_benchmark.json
│   ├── wave2_refiners_benchmark.json
│   ├── face_reid_benchmark.json
│   ├── charts/
│   │   ├── ipu_5models_benchmark.png
│   │   ├── neupro_s_detectors_and_birdnp.png
│   │   └── face_reid_and_eye_benchmark.png
│   └── visuals/                       # 8 side-by-side visual comparisons
│       ├── cmp_01_bird_744_birdnp_en.png
│       ├── cmp_02_airplane_754_en.png
│       ├── cmp_03_people_700_en.png
│       ├── cmp_04_animal_740_en.png
│       ├── cmp_05_vehicle_750_en.png
│       ├── cmp_06_facenp_v2_vip_eyes_en.png
│       ├── cmp_07_bird_pose_v4.png
│       └── cmp_08_auto_airplane_v2.png
├── measurement/                       # Independent offline host-threshold measurement suite (AGPL-3.0-only, PR #3/#4)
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
| **PCNNP 760** | `~985 KB` (`1,008,430 B`) | **Skipped (AE/AWB/ADL Scene Classifier — Keep Stock!)** | Full silicon unpack (`0x449a` broadcast LeakyReLU `1/8`, `0x7e`/`0x7f` 2-layer RLE FC head) and 1,000-image COCO inference audit proved `PCNNP 760` is Nikon's **7-class Lighting & Scene Recognition classifier** (*Blue Sky, Backlit Horizon, Overcast, Sunset/Warm, Nightscape, General, Extreme Backlight*) for AE/AWB/ADL — **not** an Auto subject-detection router. Retraining it into People/Animal/Airplane would corrupt camera white balance and metering, so it is intentionally kept stock. Auto-mode airplane detection is instead governed by `QDATA_VEH` + `QDATA_ANI` arbitration (solved by `QDATA_VEH_V2.BIN` + `QDATA_ANI_V2.BIN`). |
| **PCNNP 710** | `~132 KB` | **Deferred (Superseded by `96×64`)** | Stage-2 `32×32` human eye heatmap model with a hard resolution ceiling (`2–4 px` per eye at medium/long distance). Core pain points are already covered by **`PCNNP700.BIN`** (tighter upstream face framing and low-light/small-face recall) plus **`FACENP_V2.BIN`** (`96×64` high-res 5-point eye refinement with **6× pixel area**, zero extra NPU cost, **`-20.0%`** drift eye NME, and >10% failure rate halved from `46.7%` to `22.6%`). Deferred unless close-up reflections/eyelashes in non-NPU-assisted modes (e.g. video) later require dedicated tuning. |

---

## 2. Optimized & New Models Summary (38 Core Models + 4 Calibrated Profiles)

### 2.1 Primary IPU, NeuPro-S Slot 35 & ARM64 Models

| Category | Model | Path | Engine / Precision | Input | Size | Role & Highlights |
|---|---|---|---|---|---:|---|
| **IPU Upgrade** | **PCNNP 700 Opt** | `optimized_models/ipu/PCNNP700.BIN` | IPU / FP16 | `384×256` | `1,301,036 B` | People: +6.0 pp Low-Light, 2.6× Small-Target, -17.3% FP |
| **IPU Upgrade** | **PCNNP 740 Opt** | `optimized_models/ipu/PCNNP740.BIN` | IPU / FP16 | `384×256` | `1,165,700 B` | Animal: +8.4 pp Clean, +15.5 pp Low-Light, 9.2× Small, 2.1× Lower FP |
| **IPU Upgrade** | **PCNNP 744 v2** | `optimized_models/ipu/PCNNP744_V2.BIN` | IPU / FP16 | `384×256` | `1,543,790 B` | Bird (**High Recall**): CUB-5 Body AP `0.869`, Eye30 `0.593` |
| **IPU Upgrade** | **PCNNP 744 v3** | `optimized_models/ipu/PCNNP744_V3.BIN` | IPU / FP16 | `384×256` | `1,543,790 B` | Bird (**Ultra-Low FP**): 94.5% Clean Frames, **14.5× Lower FP**, Wild Prec `0.830` |
| **IPU Upgrade** | **PCNNP 744 v4** | `optimized_models/ipu/PCNNP744_V4.BIN` | IPU / FP16 | `384×256` | `1,543,790 B` | Bird (**Pose-Balanced, Default**): **#1 Eye30 (`0.5934`)**, #1 Frontal/Tucked/Dark Bird, `91.0%` Clean (`92.5%` w/ BIRDNP) |
| **IPU Upgrade** | **PCNNP 744 v5 (384 HD-KD)** | `optimized_models/ipu/PCNNP744_V5_384.BIN` | IPU / FP16 | `384×256` | `1,543,790 B` | Bird (**HD-KD**): Strong forest/small recall (`B6 80.2%`, `B5 48.11`, `0-bit` hardware parity); pair with eye confirmation |
| **IPU Upgrade** | **PCNNP 744 v5.1** | `optimized_models/ipu/PCNNP744_V5_1.BIN` | IPU / FP16 | `384×256` | `1,543,790 B` | Bird (**Hard-Neg Refined**): `94.9%` Idle / `89.4%` AF-ON Neg800 clean, strong wild recall (`2,510/2,963`) |
| **IPU Upgrade** | **PCNNP 744 TRUNK1** | `optimized_models/ipu/PCNNP744_TRUNK1.BIN` | IPU / FP16 | `384×256` | `1,543,790 B` | Bird (**Raw Radar Backbone**): `252/355` small birds, `B5 80.39` (raw pre-BA2 calibration; prefer `PCNNP744_RADAR1.BIN` on-camera) |
| **IPU Upgrade** | **PCNNP 744 RADAR1** | `optimized_models/ipu/PCNNP744_RADAR1.BIN` | IPU / FP16 | `384×256` | `1,543,790 B` | Bird (**BA2-Safe Dual-NPU Radar**, `PCNNP74R.BIN`): Surgical calibration of `TRUNK1` (`0` danger logits / `9,749` frames, `0-diff` parity, `235/355` small Top-1, `50/103` tiny `12–32px`, `0` dead-branch solo false eyes) |
| **IPU Cold-Boot** | **PCNNP 744 Large v4** | `optimized_models/ipu/PCNNP744_LARGE_V4.BIN` | IPU / FP16 | `384×256` | `3,745,040 B` | Expanded `3.57 MiB` single-NPU Bird Model Soup (`96.9% / 94.1%` Neg800, `89.1% / 69.8%` LaSOT Animal; requires cold-boot Large-744 loader) |
| **IPU Cold-Boot** | **PCNNP 744 Large v5** | `optimized_models/ipu/PCNNP744_LARGE_V5_384.BIN` | IPU / FP16 | `384×256` | `3,745,040 B` | Expanded `3.57 MiB` cold-boot Bird HD-KD (`0-bit` hardware parity; requires cold-boot Large-744 loader) |
| **IPU New** | **BIRDFIND** | `optimized_models/ipu/BIRDFIND.BIN` | IPU / FP16 | `384×256` | `1,543,790 B` | Finder of [`bird-af`](https://github.com/YCX81/z8-extended): best hit on the bird `92.7%` sharp / `88.9%` out of focus (stock 744 `72.8%` / `56.9%`); goes with `BIRDEXAM.BIN` |
| **IPU Upgrade** | **PCNNP 750 Opt** | `optimized_models/ipu/PCNNP750.BIN` | IPU / FP16 | `384×256` | `1,130,174 B` | Vehicle: +12.1 pp Low-Light FrontCab, 2.9× Small, Blur/Occl Rider Helmet `0 → 0.071 / 0.056` |
| **IPU Upgrade** | **PCNNP 754 Opt** | `optimized_models/ipu/PCNNP754.BIN` | IPU / FP16 | `384×256` | `1,540,614 B` | Airplane: +9.4 pp Clean, +21.8 pp Low-Light, 27× Small, Cockpit `0.513 → 0.649` |
| **NeuPro-S Upgrade** | **QData Animal Opt v1** | `optimized_models/neupro_s/QDATA_ANI.BIN` | NeuPro-S / INT16 | `384×256` | `1,083,248 B` | Auto Animal v1: 3.46× Small F1, 27.9× Low-Light F1, 81.3% Bird Eye Recall, 0 Wraps |
| **NeuPro-S Upgrade** | **QData Animal Opt v2** | `optimized_models/neupro_s/QDATA_ANI_V2.BIN` | NeuPro-S / INT16 | `384×256` | `1,083,248 B` | Auto Animal v2 (**Recommended**): **55.0% Clean F1**, **97.3% Non-Target Clean**, **7.75× Lower Small-Jet-as-Bird FP**, 0 Wraps |
| **NeuPro-S Upgrade** | **QData Vehicle Opt v1** | `optimized_models/neupro_s/QDATA_VEH.BIN` | NeuPro-S / INT16 | `384×256` | `1,042,864 B` | Auto Vehicle v1: 1.82× Clean F1, 16.1× Small F1, 40.1× Low-Light F1, 0 Wraps |
| **NeuPro-S Upgrade** | **QData Vehicle Opt v2** | `optimized_models/neupro_s/QDATA_VEH_V2.BIN` | NeuPro-S / INT16 | `384×256` | `1,042,864 B` | Auto Vehicle+Plane v2 (**Recommended**): **Beats v1 on all 5 Vehicle splits**, **94.7% FGVC Aircraft F1**, **72.2% Small-Sky F1**, **6×↓ Plane-as-Car FP**, 0 Wraps |
| **NeuPro-S New** | **BIRDNP v1** | `optimized_models/neupro_s/BIRDNP.BIN` | NeuPro-S / INT16 | `96×64` | `556,032 B` | High-Res Bird Eye Sub-Pixel Refiner + Twig Hard-Negative Filter (`495 µs` NPU) |
| **NeuPro-S New** | **BIRDNP v2** | `optimized_models/neupro_s/BIRDNP_V2.BIN` | NeuPro-S / INT16 | `96×96` | `1,116,992 B` | Dual-Scale `96×96` Bird Eye Refiner + Twig Filter (`736/736` ch `pcs<=16`, 0 Wraps) |
| **NeuPro-S New** | **FACENP v1** | `optimized_models/neupro_s/FACENP.BIN` | NeuPro-S / INT16 | `96×64` | `849,088 B` | High-Accuracy VIP Face Re-ID (`95.52%` LFW 10-Fold, `94.77%` Hard-Pose) |
| **NeuPro-S New** | **FACENP v2** | `optimized_models/neupro_s/FACENP_V2.BIN` | NeuPro-S / INT16 | `96×64` | `853,952 B` | Dual VIP Face Re-ID (`95.62%` LFW) + `96×64` 5-Pt Eye Refiner (Zero Extra NPU Ops) |
| **NeuPro-S New** | **FACENP v3 (`pcs<=16`)** | `optimized_models/neupro_s/FACENP_V3_PCS16.BIN` | NeuPro-S / INT16 | `96×96` | `1,219,136 B` | Dual-Scale `96×96` `128-D` VIP Face Re-ID + 5-Pt Eye Refiner (**Default**, `736/736` ch `pcs<=16`, Q7-vs-FP `0.99965`) |
| **NeuPro-S New** | **FACENP v4** | `optimized_models/neupro_s/FACENP_V4.BIN` | NeuPro-S / INT16 | `96×96` | `1,219,136 B` | Degradation-Hardened `96×96` `128-D` VIP Face Re-ID + 5-Pt Eye Refiner (`736/736` ch `pcs<=16`, `0-LSB` NEON parity; verify gallery migration when upgrading from v3) |
| **ARM64 New** | **BODYMDL v1 Compact 89K** | `optimized_models/arm64/BODYMDL_V1_COMPACT89K.BIN` | ARM64 / INT8 | `48×96` | `91,744 B` | **Silicon-Verified** Slot-3-resident `64-D` Torso Re-ID (`3.04 MMACs`, `~6.7 ms` NEON, live `cos 0.9954`; deploy as `BODYNP.BIN`) |
| **ARM64 New** | **BODYMDL v1 Std 142K** | `optimized_models/arm64/BODYMDL_V1_STD142K.BIN` | ARM64 / INT8 | `48×96` | `145,184 B` | Standard `142 KiB` `64-D` Torso Re-ID archive (`Market-1501` QAT Rank-1 `58.91%`) |
| **ARM64 New** | **LAND5MDL v1 / v2** | `optimized_models/arm64/LAND5MDL.BIN` · `LAND5MDL_V2.BIN` | ARM64 / INT8 | `48×48` | `29,984 B` | Lightweight 5-Point Facial Landmark Aligner (`0.32 MMACs`, `<1 ms`); `v2` is degradation-hardened (`0-LSB` parity, won `15/15` regimes) |
| **ARM64 New** | **FACEMDL A1a v1 / v2** | `optimized_models/arm64/FACEMDL_A1A.BIN` · `FACEMDL_A1A_V2.BIN` | ARM64 / INT8 | `64×64` | `106,592 B` | All-Mode CPU Face Re-ID Fallback & Dual-Model Firewall (`2.98 MMACs`); `v2` is degradation-hardened (`0-LSB` parity across `2,048` outputs) |

### 2.2 Core 2 HD Sub-NPU Models (`optimized_models/core2_hd/`, 8 Models)

Designed for the asymmetric dual-NPU pipeline in [`YCX81/z8-extended`](https://github.com/YCX81/z8-extended) (`C 4.71`), running on EXPEED 7 NeuPro-S Core 2 Slot 36 (`pcs <= 16`, `0` wraps, 5-gate `0-LSB` verified). `BIRDEXAM.BIN` runs through Slot 35 and belongs to `modules/bird-af`.

| Domain | Model | Path | Card Name (`A:\FWEXT\`) | Input / Format | Size | Highlights & Verification |
|---|---|---|---|---|---:|---|
| **Birds HD** | **BIRD_C2 v5** | `optimized_models/core2_hd/BIRD_C2_V5_BC2U.BIN` | `BIRD_C2.BIN` | `384×256` (`BC2U`) | `3,049,408 B` | **Silicon-Verified** production Bird Core 2 verifier & adaptive-crop detector (paired with `RADAR1` / `V4`) |
| **Birds HD** | **BIRD_C2 v6** | `optimized_models/core2_hd/BIRD_C2_V6_BC2U.BIN` | `BIRD_C2.BIN` | `384×256` (`BC2U`) | `3,049,408 B` | **Silicon-Verified** (`15.5 ms` / `27.9 FPS`, `NegClean 85.1/85.0%`, 5-gate `0-LSB`) |
| **Birds HD** | **BIRD_V4L_576 v1** | `optimized_models/core2_hd/BIRD_V4L_576_V1.BIN` | `BIRD_C2.BIN` | `576×384` (`BC2U`) | `1,150,528 B` | **Silicon-Verified** lightweight `1.10 MiB` `576×384` Bird HD (`27.6 ms` / `22.9 FPS`, top live GT-Eye `25.7% / 26.0%`) |
| **Birds HD** | **BIRDEXAM** | `optimized_models/core2_hd/BIRDEXAM.BIN` | `BIRDEXAM.BIN` | `384×256` (`BC2U`, 6 parts) | `1,455,408 B` | Examiner of `bird-af`, runs through Slot 35: looks closely at each find of `BIRDFIND.BIN` and gives body, head and eyes |
| **People HD** | **FACE_C2 384 v2** | `optimized_models/core2_hd/FACE_C2_384_V2.BIN` | `FACE_C2.BIN` | `384×256` (`BC2U`) | `3,049,408 B` | Degradation-hardened Photo & Video People/Face Zoom Core 2 (`99.4%` Idle / `98.3%` AF-ON clean on `3,345` negatives, 5-gate `0-LSB`) |
| **Auto HD** | **M1U384** | `optimized_models/core2_hd/M1U384.BIN` | `M1U384.BIN` | `384×256` (`M1U3`, 56ch) | `3,063,424 B` | Unified multi-subject Auto-Area Sub-NPU (`30ch` Animal + `26ch` Vehicle/Airplane) |
| **Auto HD** | **M1U480 v3** | `optimized_models/core2_hd/M1U480_V3.BIN` | `M1U480.BIN` | `480×320` (`M1U3`, 56ch) | `3,459,264 B` | High-res `480×320` 56ch Auto-Area HD Sub-NPU (`30 Hz` active pipeline in `C 4.71`, 5-gate `0-LSB`) |
| **Auto HD** | **V4L_AUTO_576 v1** | `optimized_models/core2_hd/V4L_AUTO_576_V1.BIN` | `M1U480.BIN` | `576×384` (`BC2U`, 56ch) | `1,157,888 B` | Lightweight `1.10 MiB` `576×384` 56ch Auto-Area ResFPN (`0` HW violations, 5-gate `0-LSB`) |

### 2.3 Quick Card Deployment Map (`YCX81/z8-extended` `C 4.71`, `A:\FWEXT\`)

Copy the chosen binary to `A:\FWEXT\` on the CFexpress/SD card using its exact FAT32 8.3 filename:

| Card Filename (`A:\FWEXT\`) | Recommended Source Binary | Role |
|---|---|---|
| `PCNNP744.BIN` | `optimized_models/ipu/PCNNP744_V4.BIN` *(or `V5_1` / `V3_CAL` / `V3` / `V2`)* | Primary Bird IPU0 detector (Balanced default) |
| `PCNNP74R.BIN` | `optimized_models/ipu/PCNNP744_RADAR1.BIN` | Dual-NPU Bird Radar IPU0 detector (selectable in menu, BA2-safe `TRUNK1`) |
| `BIRD_C2.BIN` | `optimized_models/core2_hd/BIRD_C2_V5_BC2U.BIN` *(or `BIRD_C2_V6_BC2U.BIN` / `BIRD_V4L_576_V1.BIN`)* | Core 2 Slot 36 Bird HD Verifier & Adaptive Crop |
| `BIRDFIND.BIN` + `BIRDEXAM.BIN` | `optimized_models/ipu/BIRDFIND.BIN` + `optimized_models/core2_hd/BIRDEXAM.BIN` | CRC-paired pair for `modules/bird-af` — requires a `z8-extended` firmware build with `modules/bird-af` (`feat/bird-af` / upcoming release) and both files must be copied together (older releases ignore them harmlessly) |
| `FACE_C2.BIN` | `optimized_models/core2_hd/FACE_C2_384_V2.BIN` | Core 2 Slot 36 Photo & Video People/Face Zoom |
| `M1U480.BIN` | `optimized_models/core2_hd/M1U480_V3.BIN` | Core 2 Slot 36 Auto-Area 480 HD Sub-NPU |
| `BODYNP.BIN` | `optimized_models/arm64/BODYMDL_V1_COMPACT89K.BIN` | Slot-3-resident ARM64 INT8 Torso Re-ID |
| `FACENP.BIN` | `optimized_models/neupro_s/FACENP_V3_PCS16.BIN` *(or `FACENP_V4.BIN`)* | Slot 35 `96×96` 128-D VIP Face Re-ID + 5-Pt Eye Refiner |
| `BIRDNP.BIN` | `optimized_models/neupro_s/BIRDNP_V2.BIN` | Slot 35 `96×96` Bird Eye Sub-Pixel Refiner + Twig Filter |
| `LAND5MDL.BIN` | `optimized_models/arm64/LAND5MDL.BIN` *(or `LAND5MDL_V2.BIN`)* | ARM64 INT8 5-Point Facial Landmark Aligner |
| `FACEMDL_A1A.BIN` | `optimized_models/arm64/FACEMDL_A1A.BIN` *(or `FACEMDL_A1A_V2.BIN`)* | ARM64 INT8 CPU Face Re-ID Fallback & Dual Firewall |

### Profile Selection Guide

#### Bird Detection (`PCNNP 744` — Which Profile Should You Pick?)

| Profile | Role | Best Shooting Scenarios | Key Strengths | Trade-offs |
|---|---|---|---|---|
| **`PCNNP744_V4.BIN`** | **Default All-Rounder (Recommended)** | Everyday birding, perched/tucked-neck birds, frontal dual-eye, dark plumage (corvids/doves), mixed foliage & open scenes | Best balance of AF-ON track-start recall on small (`49.0%`) and hard poses (`93.5%` tucked / `97.5%` dark / `89.5%` frontal) while staying quiet (`96.9%` Idle / `90.0%` AF-ON no-box clean on 2,000 negatives) | Standalone eye recall trails `V3_CAL` by `2.6–5.3 pp` on close/low-light eyes; `<64px` long-range body pickup trails `V2` |
| **`PCNNP744_V3_CAL.BIN`** *(PR #4)* | **Eye-Focused Alternative** | Close-to-medium range portraits, low-light / motion-blur eye tracking, scenes where locking the eye earliest matters most | Highest single-frame `Eye30` across all profiles (`88.3%` CUB / `69.6%` low-light / `64.7%` blur / `47.2%` frontal) via `+0.75` eye-anchor bias, while keeping `94.3%` AF-ON track-start clean rate | Slightly noisier idle preview (`94.2%` vs `V4` `96.9%`); weaker `<64px` AF-ON body track-start (`42.5%` vs `V4` `49.0%`) |
| **`PCNNP744_V3.BIN`** | **Ultra-Low False Positives** | Dense woods, twigs, reeds, water glare, and cluttered backgrounds where false boxes are unacceptable | Quietest in every camera state (`98.3%` Idle / `96.2%` AF-ON track-start / `93.5%` AF-ON no-box on 2,000 negatives; `94.5%` / `96.0%` `+BIRDNP` on 200 hard negatives) | Most conservative on `<64px` distant birds (`41.5%`) and tucked/frontal poses (`89.5%` / `85.5%`) |
| **`PCNNP744_V2.BIN`** | **Open-Sky Long-Range Search** | Open-sky BIF (birds in flight), distant `<64px` raptors/waterfowl, clean backgrounds where maximum pickup distance wins | Highest `<64px` AF-ON track-start (`63.0%`), `<64px` hard-pose (`54.7%`), and low-light body pickup (`97.0%`) | Noticeably more false positives in twig/branch clutter (`74.5%` AF-ON no-box clean vs `V4` `90.0%` / `V3` `93.5%`) |

- **Auto-Mode Subject Detection (`QDATA_VEH_V2` + `QDATA_ANI_V2` vs `V1` / `*_CAL`)**: Use **`QDATA_VEH_V2.BIN` + `QDATA_ANI_V2.BIN`** together by default — `V2` strictly improves general Vehicle and Animal performance while lifting end-to-end Auto-mode airplane lock rate from `54.9% → 71.8%` (`24.5% → 55.0%` on distant `<64px` sky jets) by eliminating `QDATA_ANI` bird hijacks (`Animal > Vehicle` tie-break) and `QDATA_VEH` plane-as-car misclassifications. If you prefer minimal empty-frame vehicle triggers on v1 without aircraft focus, see `QDATA_VEH_CAL.BIN` below.
- **Face Recognition (`FACENP_V3_PCS16` vs `FACENP_V2` vs `FACENP` vs `FACEMDL_A1A`)**: Use **`FACENP_V3_PCS16.BIN`** by default on `128-D` firmware builds (strict `pcs + extra <= 16` across all `736` NeuPro-S channels, eliminating INT16 hardware shift wrap-around while delivering `96×96` `128-D` Re-ID + 5-pt eye refinement); use **`FACENP_V2.BIN`** when maintaining a legacy `64-D` gallery (`96×64`); use **`FACENP.BIN`** when v1 compatibility is required; pair with **`FACEMDL_A1A.BIN` + `LAND5MDL.BIN`** for CPU-only coverage and mandatory dual-model cross-verification.
- **Bird Eye Refiner (`BIRDNP_V2` vs `BIRDNP`)**: Use **`BIRDNP_V2.BIN`** (`96×96` dual-scale, `pcs <= 16`) on current firmware builds with dedicated `96×96` workspace routing; keep **`BIRDNP.BIN`** (`96×64`) for legacy v1 runtime compatibility.

### Host-Threshold Calibrated Profiles (`*_CAL.BIN`, 4 files)

Four alternative files contributed via PR #3 and PR #4 in addition to the 38 core models above (derived from `PCNNP744_V3.BIN`, `PCNNP750.BIN`, and `QDATA_*` v1, prior to `PCNNP744_V4` and `QDATA_*_V2`). Each is a copy of the corresponding model with only its output "presence" biases shifted per box size so that its scores sit against the fixed score thresholds the camera body applies after the detector (800 idle / 600–400 AF-active in Birds mode; 950 for unmatched subjects in Auto/Vehicle modes; 900/800 in Animal mode). No retraining, same size, same latency. All numbers in the table below are offline, from [`measurement/`](measurement/README.md); none has been tested on a camera yet.

| File | Derived from | Change | Found / empty frames clean, good light | Same, 3 stops under |
|---|---|---|---|---|
| `optimized_models/ipu/PCNNP744_V3_CAL.BIN` | `PCNNP744_V3.BIN` | presence bias `+0.75, +0.25` (fine map: eye, head sizes), `+0.25, 0, 0` (coarse map: body sizes) | body `94.2%`, eye `92.8%`, clean `96.0%` (v3: `92.4` / `90.3` / `99.2`; v2: `93.5` / `92.0` / `95.2`) | body `84.6%`, eye `72.9%`, clean `94.2%` (v3: `78.6` / `60.2` / `97.5`) |
| `optimized_models/ipu/PCNNP750_CAL.BIN` | `PCNNP750.BIN` | presence bias `0, -0.5` (fine map), `0, +1.0` (coarse map) | `47.6%` / `98.2%` (opt: `42.2` / `99.0`; stock: `27.2` / `99.2`) | `23.7%` / `97.5%` (opt: `16.9` / `97.0`; stock: `0.5` / `100`) |
| `optimized_models/neupro_s/QDATA_ANI_CAL.BIN` | `QDATA_ANI.BIN` | objectness bias `+0.75, +0.75, -0.25, 0` | `42.8%` / `95.8%` (opt: `39.7` / `97.0`; stock: `52.6` / `80.8`) | `23.5%` / `89.2%` (opt: `18.8` / `95.5`; stock: `4.9` / `93.2`) |
| `optimized_models/neupro_s/QDATA_VEH_CAL.BIN` | `QDATA_VEH.BIN` | objectness bias `-0.75, -1.0, -1.0, -0.5` | `36.1%` / `98.8%` (opt: `64.2` / `80.5`; stock: `35.0` / `97.5`) | `19.9%` / `97.8%` (opt: `51.6` / `82.2`; stock: `1.6` / `99.8`) |

- **When to pick them**: `PCNNP750_CAL.BIN` for more frame-filling vehicles found in Vehicle mode and in Auto during video (about +4.5 points averaged over five conditions for half a point more false alarms; small vehicles lose about 2 points). `PCNNP744_V3_CAL.BIN` (revised in PR #4) as an eye-focused alternative to `PCNNP744_V4.BIN` between v2 and v3: v2-level body recall, the highest eye detection rate, and between v2 and v3 for quietness — while AF is active (body 600, whole bird 400), it keeps `90%` of no-bird frames free of any box (v3 `95%`, v2 `74%`, five-condition average) and `95%` free of a box that could start a new track (v3 `97%`, v2 `86%`), whereas `PCNNP744_V4.BIN` remains the default for harder bird poses, small-bird body track-start recall, and slightly cleaner idle/AF-ON no-box frames. `QDATA_VEH_CAL.BIN` if Auto mode with v1 shows vehicle boxes on scenes with no vehicle. `QDATA_ANI_CAL.BIN` if Auto mode with v1 is slow to pick up animals (modest gain over `QDATA_ANI.BIN`; see `measurement/`).
- **Note**: the NeuPro-S leaky-ReLU slope of `1/8` (`0.125`, `floor(v / 8)`) assumed in [`measurement/`](measurement/README.md) matches the exact slope used in my QAT simulator and training pipeline. For Auto-mode airplane tracking, prefer the newer retrained `QDATA_VEH_V2.BIN` + `QDATA_ANI_V2.BIN` pair.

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
| **744 Bird v4 (Pose-Bal)** | 1,315 | Body `0.851` / Head `0.625` / Eye30 **`0.593`** | — | Eye30 `0.269` (**42×**) | Eye30 **`0.606`** | Eye30 `0.550` | Eye30 **`0.734`** | `91.0%` (`92.5%` +BIRDNP) | `0.100` (`0.085` +BIRDNP) | `0.0 ms` |
| **754 Airplane (Stock→Opt)** | 928 | `0.441 →` **`0.535`** | `0.168 →` **`0.280`** | `0.002 →` **`0.049`** (**27×**) | `0.116 →` **`0.334`** | `0.274 →` **`0.341`** | `0.278 →` **`0.398`** | `100.0% → 99.1%` | `0.000 → 0.009` | `0.0 ms` |
| **700 People (Stock→Opt)** | 930 | `0.288 →` **`0.289`** | `0.128 →` **`0.154`** | `0.007 →` **`0.019`** (**2.6×**) | `0.080 →` **`0.140`** | `0.185 →` **`0.205`** | `0.239 →` **`0.253`** | `92.3% →` **`93.6%`** | `0.105 →` **`0.086`** | `0.0 ms` |
| **740 Animal (Stock→Opt)** | 930 | `0.489 →` **`0.574`** | `0.145 →` **`0.257`** | `0.010 →` **`0.093`** (**9.2×**) | `0.023 →` **`0.177`** | `0.198 →` **`0.306`** | `0.350 →` **`0.450`** | `90.0% →` **`95.5%`** | `0.114 →` **`0.055`** | `0.0 ms` |
| **750 Vehicle (Stock→Opt)** | 930 | `0.161 →` **`0.173`** | `0.057 →` **`0.091`** | `0.006 →` **`0.017`** (**2.9×**) | `0.019 →` **`0.076`** | `0.105 →` **`0.151`** | `0.097 →` **`0.118`** | `98.2% → 97.3%` | `0.018 → 0.032` | `0.0 ms` |

**PCNNP 744 All-Profile Head-to-Head at Exact Camera Host Thresholds (`5,219` Unseen Images across 22 Subsets)**

> Evaluated at the camera body's actual three operating states in Birds mode: **Idle Preview (`800` body/head, `801` eye)**, **AF-ON Track-Start Gate (`>700` body, `>800` head; whole-bird `cls 5` and eyes cannot start a track alone)**, and **AF-ON Any-Box (`600` body, `400` whole-bird)**.

| Unseen Subset / Metric | Stock 744 | `PCNNP744_V2` *(Open-Sky)* | `PCNNP744_V3` *(Ultra-Low FP)* | `PCNNP744_V3_CAL` *(PR #4 Eye)* | `PCNNP744_V4` *(Default)* |
|---|---:|---:|---:|---:|---:|
| **Standard CUB (`200`)** — AF-Start / Eye30 | `98.0%` / `76.5%` | `96.5%` / `86.2%` | `96.5%` / `83.2%` | `97.0%` / **`88.3%`** | `97.0%` / `85.7%` |
| **Small Bird `<64px` (`200`)** — AF-Start / Eye30 (Raw → Gated) | `20.0%` / `0.6% → 0.6%` | **`63.0%`** / `32.7% →` **`32.0%`** | `41.5%` / `34.0% → 30.1%` | `42.5%` / **`41.0%`** `→` **`32.0%`** | `49.0%` / `34.0% →` **`32.0%`** |
| **Low-Light High-ISO (`200`)** — AF-Start / Eye30 | `70.0%` / `27.5%` | **`97.0%`** / `63.3%` | `92.5%` / `59.4%` | `93.0%` / **`69.6%`** | `93.5%` / `64.2%` |
| **Defocus / Motion Blur (`200`)** — AF-Start / Eye30 | `93.0%` / `35.3%` | **`93.0%`** / `60.8%` | `88.5%` / `57.8%` | `90.0%` / **`64.7%`** | `90.5%` / `61.3%` |
| **Cluttered / Occluded (`200`)** — AF-Start / Eye30 | `92.5%` / `59.6%` | **`93.5%`** / `75.2%` | `90.0%` / `73.7%` | `93.0%` / **`78.3%`** | `93.0%` / `76.8%` |
| **Frontal Dual-Eye (`200`)** — AF-Start / Eye30 | `93.5%` / `31.9%` | `87.5%` / `39.7%` | `85.5%` / `36.4%` | `88.5%` / **`47.2%`** | **`89.5%`** / `44.2%` |
| **Tucked-Neck Perched (`200`)** — AF-Start / Head / Eye30 | `95.0%` / `44.4%` / `27.3%` | **`94.0%`** / `55.6%` / `66.9%` | `89.5%` / `47.0%` / `59.0%` | `91.5%` / `50.0%` / **`69.8%`** | `93.5%` / **`58.6%`** / `66.2%` |
| **Dark Corvid & Dove (`200`)** — AF-Start / Eye30 | `97.0%` / `66.7%` | **`97.5%`** / `79.2%` | `95.5%` / `77.3%` | `96.5%` / **`82.1%`** | **`97.5%`** / `80.7%` |
| **Small `<64px` Hard Pose (`150`)** — AF-Start / Eye30 (Gated) | `14.0%` / `0.0%` | **`54.7%` / `16.8%`** | `26.7%` / `9.9%` | `27.3%` / `11.8%` | `30.0%` / `11.2%` |
| **Real East Asian iNat (`155`)** — AF-Start / Body Rec | `88.4%` / `37.6%` | **`83.9%` / `65.1%`** | `75.5%` / `57.7%` | `78.1%` / `61.4%` | `79.3%` / `62.4%` |
| **2,000 Multi-Cond COCO Negatives** — Idle `800/801` Clean % | `54.1%` | `92.2%` | **`98.3%`** | `94.2%` | `96.9%` |
| **2,000 Multi-Cond COCO Negatives** — AF-ON Track-Start Clean % | `53.7%` | `85.8%` | **`96.2%`** | `94.3%` | `93.9%` |
| **2,000 Multi-Cond COCO Negatives** — AF-ON Any-Box `600/400` Clean % | `39.0%` | `74.5%` | **`93.5%`** | `88.4%` | `90.0%` |
| **1,000 Clutter Negatives (5-Cond)** — Idle / Start / No-Box Clean % | `49.2% / 49.7% / 35.2%` | `89.6% / 81.3% / 71.1%` | **`96.1% / 93.1% / 89.1%`** | `92.2% / 90.2% / 83.5%` | `94.6% / 89.1% / 84.6%` |

- *Note on `<64px` small-bird eye recall*: `PCNNP744_V3_CAL` produces higher raw `<64px` eye recall (`41.0%` vs `34.0%` for `V4`), but because the camera's track-start gate requires a body (`>700`) or head (`>800`) detection first, track-gated eye recall ties at `32.0%` across `V2` / `V3_CAL` / `V4`, while `V4` leads `V3_CAL` by `+6.5 pp` on body track-start (`49.0%` vs `42.5%`).

<details>
<summary>Expand per-split & per-class IPU breakdown</summary>

**PCNNP 744 Bird Per-Split Breakdown (Body AP50 / Head AP50 / Eye AP30 / Eye AP50)**

| Split | Stock 744 | PCNNP744_V2 | PCNNP744_V3 | PCNNP744_V4 (Pose-Bal) |
|---|---:|---:|---:|---:|
| Standard CUB Test (200) | `0.061 / 0.688 / 0.721 / 0.502` | `0.959 / 0.839 /` **`0.819`** `/ 0.660` | `0.954 / 0.813 / 0.788 / 0.662` | **`0.965 / 0.849`** `/ 0.808 /` **`0.676`** |
| Small Bird `<64px` (200) | `0.053 / 0.011 / 0.006 / 0.000` | **`0.620 / 0.177`** `/ 0.269 / 0.085` | `0.509 / 0.152 /` **`0.278`** `/ 0.076` | `0.569 / 0.162 / 0.269 /` **`0.106`** |
| Low-Light High-ISO (200) | `0.093 / 0.450 / 0.253 / 0.114` | **`0.951 / 0.708`** `/ 0.587 / 0.378` | `0.906 / 0.670 / 0.568 / 0.359` | `0.937 / 0.676 /` **`0.606 / 0.389`** |
| Defocus / Motion Blur (200) | `0.089 / 0.569 / 0.324 / 0.231` | **`0.897 / 0.720 / 0.558`** `/ 0.351` | `0.857 / 0.700 / 0.524 /` **`0.361`** | `0.871 / 0.718 / 0.550 / 0.359` |
| Cluttered / Occluded (200) | `0.083 / 0.546 / 0.587 / 0.415` | **`0.918 / 0.753`** `/ 0.730 /` **`0.628`** | `0.892 / 0.714 / 0.714 / 0.612` | `0.911 / 0.718 /` **`0.734`** `/ 0.621` |
| OOD COCO Wild Birds (114) | Body AP `0.074` / Prec `0.277` | Body AP **`0.170`** / Prec `0.681` | Body AP `0.163` / Prec **`0.830`** | Body AP `0.167` / Prec `0.780` |

**PCNNP 744 Pose-Stratified Unseen Benchmark (`1,105` NABirds / CUB / iNaturalist Test Images — Source: `benchmarks/bird744_pose_benchmark.json`)**

| Model | Side Profile (B/H/E Rec) | Frontal Dual-Eye (B/H/E Rec) | Tucked-Neck Perched (B/H/E Rec) | Dark Corvid & Dove (B/H/E Rec) | Small `<64px` Hard Pose (B/H/E Rec) | Real East Asian iNat (AP / Rec / Prec) |
|---|---:|---:|---:|---:|---:|---:|
| **Stock 744** | `0.330 / 0.820 / 0.780` | `0.400 /` **`0.665`** `/ 0.317` | `0.615 / 0.475 / 0.288` | `0.310 / 0.780 / 0.667` | `0.100 / 0.020 / 0.000` | `0.138 / 0.349 / 0.335` |
| **PCNNP744_V2** | `0.970 / 0.845 /` **`0.890`** | `0.870 / 0.590 / 0.395` | `0.905 / 0.556 /` **`0.669`** | `0.950 / 0.760 / 0.778` | **`0.667 / 0.218 / 0.168`** | **`0.630 / 0.661`** `/ 0.887` |
| **PCNNP744_V3** | `0.965 / 0.830 / 0.870` | `0.850 / 0.545 / 0.362` | `0.875 / 0.485 / 0.576` | `0.945 / 0.720 / 0.768` | `0.487 / 0.204 / 0.155` | `0.559 / 0.577 / 0.924` |
| **PCNNP744_V4 (Pose-Bal)** | **`0.980 / 0.860 / 0.890`** | **`0.875`** `/ 0.590 /` **`0.440`** | **`0.910 / 0.591`** `/ 0.655` | **`0.950 / 0.795 / 0.797`** | `0.573 / 0.204 / 0.149` | `0.614 / 0.630 /` **`0.937`** |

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
| **QDATA_ANI.BIN (Opt v1)** | `53.7%` (`70.6%`) | **`44.4%`** (**`42.7%`**, **3.46×**) | `19.8%` (`28.7%`, 27.9×) | `43.4%` | `43.5%` | `95.0%` (`0.057`, 2.4×↓) | **`0`** |
| **QDATA_ANI_V2.BIN (Opt v2)** | **`55.0%`** (**`71.6%`**) | `38.1%` (`35.3%`, 3.0×) | **`20.8%`** (**`34.7%`**, **29.2×**) | **`45.0%`** | **`45.3%`** | **`97.3%`** (**`0.033`**, **4.1×↓**) | **`0`** |
| **QData Vehicle (Stock)** | `19.0%` (`35.6%`) | `1.7%` (`1.3%`) | `0.5%` (`1.3%`) | `7.8%` | `12.0%` | `96.7%` (`0.033`) | `2,529` |
| **QDATA_VEH.BIN (Opt v1)** | `34.6%` (**`59.9%`**, 1.82×) | `27.7%` (`26.7%`, 16.1×) | `19.3%` (`38.7%`, 40.1×) | `24.1%` (3.09×) | `26.6%` (2.21×) | `95.3%` (`0.047`) | **`0`** |
| **QDATA_VEH_V2.BIN (Opt v2)** | **`35.0%`** (`58.1%`, **1.84×**) | **`31.0%`** (**`32.0%`**, **18.0×**) | **`24.9%`** (**`46.0%`**, **51.9×**) | **`31.1%`** (**3.98×**) | **`27.5%`** (**2.29×**) | `93.0%` (`0.077`) | **`0`** |

- **`QDATA_ANI_V2.BIN` Bird-Eye Sub-Part Gains**: Clean CUB Bird Eye Recall `54.3% → v1 81.3% →` **`v2 82.2%`**, Low-Light `0.0% → v1 27.4% →` **`v2 35.5%`** (+8.1 pp over v1), Defocus Blur `17.7% → v1 61.3% →` **`v2 62.9%`**, Clutter/Occl `32.3% → v1 59.7% →` **`v2 62.9%`**.

**Auto-Mode Airplane & Cross-Class Anti-Bird-Hijack Benchmark (`697` Strictly Unseen Aircraft + `497`-Frame Joint Auto Arbitration — Source: `benchmarks/neupro_s_auto_airplane_v2_benchmark.json`)**

> Root cause of weak Auto-mode airplane stickiness: in Auto mode, `PCNNP 754` is inactive and EXPEED 7 runs `QDATA_ANI` + `QDATA_VEH` with a hardcoded **`Animal/Bird > Vehicle/Airplane`** priority tie-break. `QDATA_ANI` v1 falsely tagged **31.0%** of distant `<64px` sky jets as birds (62 false bird boxes on 200 jets), hijacking Auto mode away from `QDATA_VEH`, while `QDATA_VEH` v1 lacked aircraft fuselage/cockpit training coverage and emitted `cls 0` car FPs on airplanes.

| Unseen Airplane Suite | Metric | Stock (`ANI + VEH`) | Opt v1 (`ANI + VEH`) | **Opt v2 (`ANI_V2 + VEH_V2`)** |
|---|---|---:|---:|---:|
| **COCO Val Airplanes (`97` imgs, `142` GT)** | Plane F1 / Img Hit / `<64px` Rec / Car FP | `35.0%` / `37.1%` / `5.4%` / `0` | `52.0%` / `61.9%` / `16.2%` / `6` | **`55.5%`** / **`66.0%`** / **`21.6%`** / **`1`** |
| **FGVC-Aircraft Test Clean (`250` imgs)** | Plane F1 / Cockpit Dets / Car FP | `80.3%` / `21` / `4` | `90.3%` / `143` / `19` | **`94.7%`** / **`152`** / **`3`** (**6.3×↓**) |
| **FGVC Small `<64px` Banked Sky (`200` imgs)** | Plane F1 / Recall / Car FP | `13.0%` / `7.0%` / `2` | `64.9%` / `48.0%` / `3` | **`72.2%`** / **`56.5%`** / **`1`** |
| **FGVC Low-Light & Blur (`150` imgs)** | Plane F1 / Img Hit / Cockpit Dets / Car FP | `48.5%` / `34.7%` / `3` / `1` | `85.2%` / `84.7%` / `37` / `8` | **`94.4%`** / **`94.7%`** / **`58`** / **`2`** |
| **`QDATA_ANI` Cross-Class Bird FP (`200` Small Sky Jets)** | Bird FP Boxes / Zero-FP Clean % | `44` / `76.0%` | `62` / `67.5%` | **`8`** (**7.75×↓**) / **`94.5%`** |
| **`QDATA_ANI` Cross-Class Bird FP (All `497` Planes)** | Bird FP Boxes / Zero-FP Clean % | `65` / `85.5%` | `75` / `81.5%` | **`14`** (**5.4×↓**) / **`96.2%`** |
| **End-to-End Auto-Mode Airplane Lock (`200` Small Sky)** | True Plane Lock (`Animal > Vehicle` sim) | `4.0%` (`8/200`) | `24.5%` (`49/200`) | **`55.0%`** (`110/200`, **2.24× v1 / 13.8× Stock**) |
| **End-to-End Auto-Mode Airplane Lock (All `497` Planes)** | True Plane Lock (`Animal > Vehicle` sim) | `38.8%` (`193/497`) | `54.9%` (`273/497`) | **`71.8%`** (`357/497`, **+16.9 pp vs v1**) |

**`BIRDNP.BIN` Two-Stage `96×64` Refiner & Twig Filter (`495 µs` NPU / `< 1.0 ms` End-to-End)**
- **Standalone Metrics**: CUB vs Hard-Neg Twig Filter **ROC-AUC = `0.9749`** (`0.9458` combined with OOD wild COCO); `96×64` bird-eye median error **`2.60 px`** (NME `3.76%`, PCK@0.05 = `76.9%`, PCK@0.10 = `91.8%`), eye visibility AUC = `0.9198`.

| Stage-1 Detector | Non-Bird Clean % (Alone → +BIRDNP) | Non-Bird FP/img (Alone → +BIRDNP) | `<64px` Eye Recall (384 → +96×64) | `<64px` Eye PCK@0.05 | `<64px` Median Eye Err |
|---|---:|---:|---:|---:|---:|
| **Stock 744** | `59.0% →` **`69.5%`** | `0.940 →` **`0.595`** (36.7% vetoed) | `1.0% →` **`13.2%`** | `0.5% →` **`5.4%`** | `8.19 → 24.42 px` (2→27 dets) |
| **PCNNP744_V2** | `82.0% →` **`87.5%`** | `0.220 →` **`0.160`** (27.3% vetoed) | `35.3% →` **`52.5%`** | `19.6% →` **`43.1%`** (**2.20×**) | `6.50 →` **`2.40 px`** (**2.71×↓**) |
| **PCNNP744_V3** | `94.5% →` **`96.0%`** | `0.065 →` **`0.050`** (**18.8×↓ vs Stock**) | `33.8% →` **`45.1%`** | `20.6% →` **`36.3%`** (**1.76×**) | `6.25 →` **`2.55 px`** (**2.45×↓**) |
| **PCNNP744_V4** | `91.0% →` **`92.5%`** | `0.100 →` **`0.085`** (**11.1×↓ vs Stock**) | — | — | — |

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

> Quantization Fidelity & EXPEED 7 NeuPro-S `pcs <= 16` Hardware Constraint: Zero INT32 overflows and zero INT16 wrap-arounds across `53,941` evaluated faces (`FACENP.BIN` + `FACENP_V2.BIN`, FP32-vs-INT16 mean cosine **`0.9963`**). On EXPEED 7 NeuPro-S silicon, per-channel `pcs + extra > 16` triggers a 16-bit post-shift wrap-around (`clip(vr << (32 - p)) ^ 0x8000`) that collapses downstream features; both **`FACENP_V3_PCS16.BIN`** (`96×96` `128-D`, `736/736` channels `pcs ∈ [15, 16]`, `extra = 0`, `pss = 14`, Q7-vs-FP cosine **`0.99965`**, 5-pt max error `0.021 px`, Rank-1 `100%` / `AUC 1.0000` under exact silicon simulation) and **`BIRDNP_V2.BIN`** (`96×96`, `736/736` channels `pcs <= 16`) strictly satisfy this rule with `0` overflows and `0` wraps.

---

## 4. Side-by-Side Visual Comparisons (Stock vs Optimized)

All 8 visual comparison sheets below were rendered directly on strictly held-out unseen test images and real multi-person scenes, illustrating qualitative differences across **standard detection, distant small targets (`<64px`), low-light / high-ISO, blur & occlusion, hard-negative false-positive rejection, frontal/tucked/dark bird poses, Auto-mode airplane & anti-bird-hijack arbitration, VIP multi-face locking, and `96×64` high-resolution eye refinement**.

| # | Model / Suite | Key Comparison Dimensions | Visual Contrast Highlights | Full Unseen Test-Set Gains |
|---|---|---|---|---|
| 1 | **Bird `PCNNP 744` (`v2`/`v3`) + `BIRDNP 96×64`** | Standard / `<64px` small bird / low-light / non-bird hard negative | Stock misses body & small bird and fires 5 false boxes on a fish → `v2`/`v3` lock body+head+eye cleanly; `v3`+`BIRDNP` achieves zero FP and refines small-bird eye error from `15.0 → 2.1 px` | Small-bird eye recall **`1.0% → 52.5%`**; negative FP **`0.94 → 0.05` / img (18.8×↓)** |
| 2 | **Airplane `PCNNP 754`** | Standard / `<64px` small plane / low-light / heavy occlusion | Stock misses cockpit and outputs `0 boxes` on small, dark, and occluded scenes → Opt locks fuselage, nose, and cockpit across all four | Clean mAP **`44.1% → 53.5%`**; `<64px` **27×**; low-light **`+21.8 pp`** |
| 3 | **People `PCNNP 700`** | `<64px` distant person / dark dining room / clutter / wildlife negative | Stock outputs `0 boxes` on small/dark/cluttered people and falsely labels a wildebeest as a torso → Opt detects all scenes with `0 FP` on negatives | `<64px` **2.6×**; low-light **`+6.0 pp`**; non-people FP **`-17.3%`** |
| 4 | **Animal `PCNNP 740`** | Standard eye lock / `<64px` small animal / dark dog+cat / skateboarder negative | Stock misses dark pets (`0 boxes`) and fires 2 false boxes on a skateboarder → Opt locks both left/right eyes with exact polarity in darkness and outputs `0 FP` on negatives | Clean mAP **`48.9% → 57.4%`**; `<64px` **9.2×**; low-light eye **`2.0% → 25.5%` (12.7×)**; FP **2.08×↓** |
| 5 | **Vehicle `PCNNP 750`** | `<64px` distant vehicle / dark freight train / motion-blurred cyclist / equestrian negative | Stock misses small vehicle, dark locomotive, and cyclist helmet while falsely triggering on an equestrian helmet → Opt locks the true cyclist helmet and rejects the equestrian negative | `<64px` **2.9×**; low-light FrontCab **`+12.1 pp`**; blur/occl helmet **`0.0% → 7.1%`** |
| 6 | **Face `FACENP_V2` (Dual Head)** | Multi-person VIP target lock + `96×64` tilted-face eye refinement | Stock repeatedly locks bystanders in group shots and `48×48` landmarks drift outside eye sockets → `FACENP_V2` locks VIP **`4/4`** and slashes tilted-face eye NME from **`22%–36% → 1.4%–4.8%`** | LFW **`95.62%`** (drift **`94.98%`**); drift eye error **`-20.0%`**, failure rate **`46.7% → 22.6%`** |
| 7 | **Bird `PCNNP 744 v4` (Pose-Balanced)** | Frontal dual-eye / tucked-neck / dark dove / `<64px` hard pose / real iNat pigeons | `v3` misses frontal left eye, tucked-neck head, dark dove eye, and crouched dark pigeon → `v4` locks all five hard poses cleanly | #1 Eye30 **`0.5934`**; Frontal Eye **`+7.8 pp`**, Tucked Head **`+10.6 pp`**, iNat Prec **`93.7%`** |
| 8 | **Auto Mode `QDATA_VEH_V2` + `QDATA_ANI_V2`** | COCO/FGVC planes / `<64px` banked sky jet / `QDATA_ANI` bird-hijack rejection | `v1` emits false `CAR` boxes on aircraft & `QDATA_ANI` v1 flags sky jets as `FP_BIRD` → `v2` locks pure `PLN+NOS+CKP` with `0` car FP and `0` bird hijack | Joint Auto Plane Lock **`38.8% → 54.9% → 71.8%`**; Small Sky **`4.0% → 24.5% → 55.0%`** |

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

### 4.7 Bird `PCNNP 744 v4` Pose-Stratified 4-Way Comparison (`Stock` vs `v2` vs `v3` vs `v4`)
- Addresses real-world non-profile bird failures (frontal stare, tucked-neck compact silhouettes, dark corvids/doves) via NABirds/iNaturalist sampling, narrowed synthetic twig-knot scale collision, and multi-label dual-eye same-cell encoding.
- Across all 5 unseen hard-pose rows (frontal dual-eye, tucked-neck raptor, dark dove in foliage, `<64px` hard-pose bird, and real East Asian iNaturalist pigeons), `PCNNP744_V4` recovers every head/eye box dropped by `v3` and captures the crouched dark pigeon missed by both `v2` and `v3`.

![PCNNP 744 v4 Pose-Stratified 4-Way Comparison](benchmarks/visuals/cmp_07_bird_pose_v4.png)

### 4.8 Auto-Mode Airplane & Anti-Bird-Hijack (`QDATA_VEH_V2` + `QDATA_ANI_V2`, 3-Way `Stock` vs `v1` vs `v2`)
- **Rows 1–4 (`QDATA_VEH` Stock vs v1 vs v2)**: `v2` eliminates false `CAR (c0)` boxes triggered on warbirds, DC-3 landing gear, and even tiny `<64px` sky jets (Row 4: `v1` tags the sky jet as `CAR:981`, `v2` cleanly locks `PLN:1000`), while adding crisp `PCNNP754`-distilled `NOS` + `CKP` locks on airliners.
- **Row 5 (`QDATA_ANI` Anti-Bird-Hijack)**: On twin jets flying above Sydney Harbour Bridge, both Stock (`FP_BIRD:984`) and `v1` (`FP_BIRD:953`) falsely classify the jets as birds — hijacking Auto mode via Nikon's `Animal > Vehicle` priority — whereas **`QDATA_ANI_V2` outputs a clean `0 det` frame**, allowing Auto mode to lock the aircraft cleanly.

![Auto-Mode Airplane and Anti-Bird-Hijack v2 Comparison](benchmarks/visuals/cmp_08_auto_airplane_v2.png)

---

## 5. Checksum Verification

```bash
shasum -a 256 -c SHA256SUMS.txt
```

---

## 6. License & Usage Terms

All original model weights (`optimized_models/`), benchmark data/charts (`benchmarks/`), measurement records (`measurement/`), and documentation (`Copyright (c) 2026 YCX81 and repository contributors`) are licensed under **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (`CC BY-NC-SA 4.0`)** with an explicit **Commercial Photography & Video Production Exception**:

- **Allowed**: Personal and commercial photographers/filmmakers may freely load and use these models on their cameras to shoot, deliver, and sell photos, video, and audio (captured media output is completely unrestricted — see [EXCEPTIONS.md](EXCEPTIONS.md)).
- **Not allowed**: Selling, paywalling, commercially redistributing, bundling into paid firmware/card kits, or offering paid flashing/installation services using these model files without separate written permission.
- **Attribution & ShareAlike**: Any redistribution or derivative weights must keep clear attribution to **`YCX81/expeed7-models`** and be shared under `CC BY-NC-SA 4.0`.
- **Third-party exclusion**: Baseline reference weights under `e7_weights/` are excluded from this license grant; see [LICENSE](LICENSE), [EXCEPTIONS.md](EXCEPTIONS.md), and [NOTICE.md](NOTICE.md) for full terms.

