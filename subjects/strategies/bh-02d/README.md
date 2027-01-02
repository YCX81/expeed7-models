<!-- SPDX-License-Identifier: GPL-3.0-only OR CC-BY-NC-SA-4.0 -->
# BH-02d Same-Frame Eye-Selection Strategy · BH-02d 同帧选眼与防跳策略

Clean-room C11 reference implementation and `S1–S9` host test suite for the **`ye602a.furrykon`** subject eye-selection strategy against the frozen RFC v0.2 Eye Rev 3 interface (`6f3a1d7`, `e7_af_strategy_v0.h`).

洁净室 C11 `BH-02d` 同帧选眼与防跳参考实现及 `S1–S9` 主机回归测试，严格遵循冻结的 RFC v0.2 Eye Rev 3 接口（`6f3a1d7`）。

- **No camera addresses / no firmware dependencies / no mutable globals / no heap allocation / no ZSP packaging**: each camera Port supplies coordinate mapping, capability negotiation, strategy registration, and writeback.
- **Guard-frame empty pick**: in single-eye occlusion guard frames (`S3`, `S9`), `pick()` returns `E7_AF_OK` with `{E7_AF_NO_INDEX, E7_AF_NO_INDEX}` to advance accepted state and suppress default fallback.

## Per-File Licenses · 逐文件许可

| File | Author / Origin | License |
| :--- | :--- | :--- |
| `bh02d.h`, `bh02d.c` | `ye602a` ([FurryKON@e403232](https://github.com/ye602a/FurryKON/tree/e403232fb39aba075ba1ff0dc53ca0814b46c22c/strategies/bh-02d)) | `GPL-3.0-only OR CC-BY-NC-SA-4.0` (+ `EXCEPTIONS.md`) |
| `bh02d_rfc_v02_test_vectors.json` (+ `.license`) | `ye602a` (FurryKON Contributors) | `GPL-3.0-only OR CC-BY-NC-SA-4.0` |
| `vectors.py`, `test.sh`, `README.md`, `LICENSE-DUAL.md` | `ye602a` | `GPL-3.0-only OR CC-BY-NC-SA-4.0` |
| `e7_af_strategy_v0.h` | `YCX81` ([z8-extended@6f3a1d7](https://github.com/YCX81/z8-extended/blob/6f3a1d7dd9ce2228d9a8e30794f2d892c7ca393d/docs/rfc/subject-service/include/e7_af_strategy_v0.h)) | `GPL-3.0-only` |

## Scenario Coverage (`S1–S9`)

- `S1_small_eye_admission_before_after`: `384×256` inverse-ROI transform, edge trimming, and small-eye extent admission (`8 px` stock vs `2 px` mode-6).
- `S2_eye_bank_dropout_brief_hold_and_recovery`: brief 1–3 frame single-bank dropout hold and clean recovery.
- `S3_single_eye_occlusion_4th_frame_flip_non_collision`: 3-frame occlusion guard (deliberate empty pick advancing `opposite`) and 4th-frame side flip with `secondary == E7_AF_NO_INDEX`.
- `S4_head_motion_compensated_fast_pan`: head-motion-compensated fast pan (`+24 px/frame × 8`), zero false holds.
- `S5_dominance_hysteresis_1p8x_400001us`: `1.8×` dominance hysteresis and `400,001 µs` timer boundary.
- `S6_fallback_distance_64d2_le_25w2`: unpaired fallback distance gate (`64·d² <= 25·W²`).
- `S7_manual_lock_next_prev_override_and_cancel`: manual `E7_AF_NEXT_EYE` / `E7_AF_PREV_EYE` lock through occlusion until `E7_AF_CANCEL`.
- `S8_multi_head_parent_isolation`: multi-head same-frame `parent_index` isolation.
- `S9_dual_bank_same_eye_dedup`: dual-bank same-eye overlap deduplication regression (identical center, `>= 50%` overlap, tilted pair, guard-frame empty pick).

## Reproducible Host Verification · 主机复测命令

```sh
sh subjects/strategies/bh-02d/test.sh
```

Override compiler or external RFC header directory if desired:

```sh
CC=gcc INCLUDE_DIR=/path/to/z8-extended/docs/rfc/subject-service/include sh subjects/strategies/bh-02d/test.sh
```
