# Legal Notices, Attribution & License Boundaries

`expeed7-models` is an independent research repository of optimized EXPEED 7 subject-detection, eye-refinement, and VIP Re-ID models alongside reproducible benchmark results. It is **not affiliated with, sponsored by, or endorsed by Nikon Corporation** or CEVA, Inc.

## License & Mandatory Attribution (`CC BY-NC-SA 4.0` + Photography Exception)

Unless explicitly excluded below, all original model weights, benchmark data, visual comparisons, manifests, and documentation in this repository (`Copyright (c) 2026 YCX81 and repository contributors`) are licensed under **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (`CC BY-NC-SA 4.0`)**, subject to the additional commercial photography and video production permission in [EXCEPTIONS.md](EXCEPTIONS.md). See [LICENSE](LICENSE) for the unmodified license text.

### Covered Original Material
- `optimized_models/` — all 42 newly trained, distilled, calibrated, and quantized EXPEED 7 IPU, NeuPro-S, Core 2 HD, and ARM64 NEON model weights authored by `YCX81` and repository contributors;
- `benchmarks/` and `measurement/` — benchmark JSON reports, comparison charts, visual grids, and silicon measurement records;
- `MANIFEST.json`, `SHA256SUMS.txt`, `README.md`, and `README.zh-CN.md`.

### Redistribution Requirements
Any redistribution, mirror, firmware/model pack, or derivative work (including fine-tuning, distillation, re-quantization, or pruning derived from `optimized_models/`) **MUST**:
1. Retain copyright and attribution notices pointing clearly to **`YCX81/expeed7-models`** (`https://github.com/YCX81/expeed7-models`) and preserve `LICENSE`, `EXCEPTIONS.md`, and `NOTICE.md`;
2. Indicate clearly if modifications were made;
3. Remain **NonCommercial** (except for camera operation and media output as permitted by [EXCEPTIONS.md](EXCEPTIONS.md));
4. Distribute any adapted or derived weights under the same **`CC BY-NC-SA 4.0`** license (ShareAlike).

## Third-Party & Baseline Exclusions

- **`e7_weights/` (Baseline Reference Weights)**: The 7 EXPEED 7 baseline reference files under `e7_weights/` are third-party reference baselines retained solely for reproducible stock-vs-optimized benchmarking. They are **not authored by `YCX81` or repository contributors** and are **excluded** from the `CC BY-NC-SA 4.0` grant in [LICENSE](LICENSE) and the additional permission in [EXCEPTIONS.md](EXCEPTIONS.md). No rights to Nikon firmware, weights, or proprietary assets are granted by this repository.
- **Trademarks**: `Nikon`, `EXPEED`, `Z8`, `Z9`, and `NeuPro` are trademarks of their respective owners and are used strictly to identify hardware/interoperability targets.

## Community subjects

Source files under `subjects/` use their individual SPDX notices. The Python SDK, CLI, C reader, layout table and host tests are distributed under [GPL-3.0-only](subjects/sdk/GPL-3.0-only.txt). The existing asset permissions remain unchanged. Check each contributor's SOURCE.JSON, license and additional permissions before redistribution.

The FurryKON metadata example and calibration digests refer to [ye602a's upstream exporter](https://github.com/ye602a/FurryKON/tree/e403232fb39aba075ba1ff0dc53ca0814b46c22c) and its [asset terms](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/EXCEPTIONS.md). The example reformats the metadata for documentation. See the [community discussion](https://github.com/YCX81/expeed7-models/issues/7) for contributor reports. Each matrix row links its source.
