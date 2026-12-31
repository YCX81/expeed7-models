# Camera compatibility

[简体中文](MATRIX.zh-CN.md) · [Submission guide](CONTRIBUTING.md)

Generated from target profiles and individual reports. A dash means unverified. Tests on another loader do not establish ZSP2 support. No camera is cleared for deployment here.

## SDK export

| Target | Camera | Firmware | Runtime | Output | Recovery |
|---|---|---|---|---|---|
| [z50ii-c103](targets/z50ii-c103.json) | Z50II | C1.03 | Two-pass loader | Report only | cold-boot |
| [z5ii-c120](targets/z5ii-c120.json) | Z5II | C1.20 | FurryKON card loader | Report only | unknown |
| [z6iii-c201](targets/z6iii-c201.json) | Z6III | C2.01 | Community card loader | Report only | unknown |
| [z8-c311](targets/z8-c311.json) | Z8 | C3.11 | ZSP2 prototype | Lab only | unknown |
| [z9-pending](targets/z9-pending.json) | Z9 | pending | pending | Report only | unknown |

## Evidence by revision

Feature tiers describe the declared AF stack only. Open each row for its original scope. Field results never transfer between versions.

| ID | Target | Subject · layout | Revision | Features | Offline | Simulation | Load + rollback | Field AF |
|---|---|---|---|---|---|---|---|---|
| [1](records/z50ii-loader.json) | z50ii-c103 | loader.z8m1 · pcnnp754-v1 | v4.2.1 | — | Pass | Pass | — | — |
| [2](records/z5ii-v33c.json) | z5ii-c120 | ye602a.furrykon · pcnnp754-v1 | V3.3C | — | Pass | — | — | Pass |
| [3](records/z5ii-v41.json) | z5ii-c120 | ye602a.furrykon · pcnnp754-v1 | V4.1 | — | Pass | — | — | — |
| [4](records/z6iii-v33c.json) | z6iii-c201 | ye602a.furrykon · pcnnp754-v1 | V3.3C | — | — | — | — | Pass |
| [5](records/z6iii-v41.json) | z6iii-c201 | ye602a.furrykon · pcnnp754-v1 | V4.1 | — | — | — | Partial | — |
| [6](records/z8-v33c.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V3.3C | Load-only / Degraded | Pass | — | — | — |
| [7](records/z8-v41.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V4.1 | Load-only / Degraded | Pass | — | — | — |

Only rows with reported details are shown below. Feature flags describe the specific runtime above.

## AF feature reports

| ID | BH-02d | 2 px | RANK | Top-32 | ROI | HUD |
|---|---|---|---|---|---|---|
| 5 | Yes | — | — | — | — | — |
| 6 | — | — | No | — | — | — |
| 7 | — | — | No | — | — | — |

## Switching and media

| ID | Slot · card | Hot | Cold | Bad input clean | Exclusive gate | Removal | Format |
|---|---|---|---|---|---|---|---|
| 1 | — · — | — | — | Pass | Partial | Partial | — |
| 5 | — · — | — | Pass | — | — | — | — |

## Eye tracking and display

| ID | Manual eyes | Occlusion | Cold AF | Menu | Hot HUD | Cold HUD |
|---|---|---|---|---|---|---|
| 5 | Pass | Pass | Pass | — | — | Partial |

## What was tested

1. [Z50II two-pass loader](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8247350411) · Loader tests only (740/744/754). Invalid input stops before writing. A partial write isolates the slot until reload or cold boot. Hardware pending.
2. [Z5II FurryKON](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8246810808) · Author reports real-world tracking on C1.20. The source submission and the camera loader are separate.
3. [FurryKON exporter](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8246810808) · Weights checked offline. The Z5II contributor also reports a delayed cold HUD redraw without identifying the exact weight revision.
4. [Z6III community port](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8249023046) · Contributor reports field tracking with V3.3C. No inference about other versions.
5. [Z6III community port](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8249023046) · Cold attach and eye tests reported. HUD needs a redraw. A four-hour recording does not establish field AF or rollback.
6. [Host reader + RFC adapter](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/tests/test_subject_pack_export.py) · Offline ZSP2 export and readback only. The isolated ZSP2 has no RANK sidecar.
7. [Host reader + RFC adapter](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/tests/test_subject_pack_export.py) · Offline ZSP2 export and readback only. The isolated ZSP2 has no RANK sidecar.
