<!-- SPDX-License-Identifier: GPL-3.0-only OR CC-BY-NC-SA-4.0 -->
# Dual-License Grant for `subjects/strategies/bh-02d/`

As the sole copyright holder and original author of the clean-room `BH-02d` same-frame eye-selection strategy reference C implementation, test harness, and RFC v0.2 (`6f3a1d7`) test vectors (`bh02d.h`, `bh02d.c`, `bh02d_rfc_v02_test_vectors.json`, `bh02d_rfc_v02_test_vectors.json.license`, `vectors.py`, `test.sh`, `README.md`, `LICENSE-DUAL.md`), **ye602a (折纸千野)** hereby grants an explicit dual license over these files under **either**:

1. **GNU General Public License v3.0 only (`GPL-3.0-only`)**; **OR**
2. **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (`CC-BY-NC-SA-4.0`)**, together with the Commercial Photography Permission in [FurryKON `EXCEPTIONS.md`](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/EXCEPTIONS.md).

This dual license allows upstream and cross-camera projects such as [`YCX81/z8-extended`](https://github.com/YCX81/z8-extended) (`GPL-3.0-only`), [`YCX81/expeed7-models`](https://github.com/YCX81/expeed7-models) (`CC-BY-NC-SA-4.0`), and Fenestra-based camera ports to compile and verify the same canonical `BH-02d` source and test vectors without license friction.

## Third-Party Frozen Interface Header

- `e7_af_strategy_v0.h` is an unmodified copy of the frozen RFC v0.2 Eye Rev 3 header from [`YCX81/z8-extended@6f3a1d7`](https://github.com/YCX81/z8-extended/blob/6f3a1d7dd9ce2228d9a8e30794f2d892c7ca393d/docs/rfc/subject-service/include/e7_af_strategy_v0.h) and remains under its original **`GPL-3.0-only`** license (included here for offline host verification; ports may override with `-I` / `INCLUDE_DIR`).
