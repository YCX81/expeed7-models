# Camera compatibility

[简体中文](MATRIX.zh-CN.md) · [Submission guide](CONTRIBUTING.md)

Generated from target profiles and individual reports. A dash means unverified. Tests on another loader do not establish ZSP2 support. No camera is cleared for deployment here.

## SDK export

Recovery describes the loader mechanism. On-camera load + rollback records hardware tests for each revision.

| Target | Camera | Firmware | Runtime | Output | Recovery | Evidence |
|---|---|---|---|---|---|---|
| [z50ii-c103](targets/z50ii-c103.json) | Z50II | C1.03 | Two-pass loader | Report only | cold-boot | [Source](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8247350411) |
| [z5ii-c120](targets/z5ii-c120.json) | Z5II | C1.20 | FurryKON card loader | Report only | cold-boot | [Source](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8252085203) |
| [z6iii-c201](targets/z6iii-c201.json) | Z6III | C2.01 | Community card loader | Lab only | runtime | [Source](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8304129434) |
| [z8-c311](targets/z8-c311.json) | Z8 | C3.11 | ZSP2 prototype | Lab only | runtime | [Source](https://github.com/YCX81/z8-extended/issues/13#issuecomment-8093077140) |
| [z9-pending](targets/z9-pending.json) | Z9 | pending | pending | Report only | unknown | [Source](https://github.com/YCX81/expeed7-models/issues/7) |

## Evidence by revision

Feature tiers describe the declared AF stack only. Open each row for its original scope. Field results never transfer between versions.

| ID | Target | Subject · layout | Revision | Runtime | Features | Offline | Simulation | On-camera load + rollback | Field AF |
|---|---|---|---|---|---|---|---|---|---|
| [1](records/z50ii-loader.json) | z50ii-c103 | loader.z8m1 · pcnnp754-v1 | v4.2.1 | Z50II two-pass loader | — | Pass | Pass | — | — |
| [2](records/z5ii-v33c.json) | z5ii-c120 | ye602a.furrykon · pcnnp754-v1 | V3.3C | Z5II FurryKON | — | Pass | — | — | Pass |
| [3](records/z5ii-v41-osd.json) | z5ii-c120 | ye602a.furrykon · pcnnp754-v1 | V4.1 | Konestra-Z5II v0.6.0 RC3 | — | — | — | — | — |
| [4](records/z5ii-v41.json) | z5ii-c120 | ye602a.furrykon · pcnnp754-v1 | V4.1 | FurryKON exporter | — | Pass | — | — | — |
| [5](records/z6iii-v33c.json) | z6iii-c201 | ye602a.furrykon · pcnnp754-v1 | V3.3C | Z6III community port | — | — | — | — | Pass |
| [6](records/z6iii-v41.json) | z6iii-c201 | ye602a.furrykon · pcnnp754-v1 | V4.1 | Z6III community port | — | — | — | Partial | — |
| [7](records/z6iii-zsp2-v41.json) | z6iii-c201 | ye602a.furrykon · pcnnp754-v1 | V4.1 | Fenestra Z6III ZSP2 v2 loader | — | Pass | — | Pass | — |
| [8](records/z8-v33c-prototype.json) | z8-c311 | ye602a.furrykon.v33c.zsp2 · pcnnp754-v1 | V3.3C | ZSP2 prototype · QEMU 11.1.1 | — | — | Pass | — | — |
| [9](records/z8-v33c-qemu.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V3.3C | ZSP2 prototype · QEMU 11.1.1 | Load-only / Degraded | — | Pass | — | — |
| [10](records/z8-v33c.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V3.3C | Host reader + RFC adapter | Load-only / Degraded | Pass | — | — | — |
| [11](records/z8-v41-qemu.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V4.1 | ZSP2 prototype · QEMU 11.1.1 | Load-only / Degraded | — | Pass | — | — |
| [12](records/z8-v41.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V4.1 | Host reader + RFC adapter | Load-only / Degraded | Pass | — | — | — |

Only rows with reported details are shown below. Feature flags describe the specific runtime above.

## AF feature reports

| ID | BH-02d | 2 px | RANK | Top-32 | ROI | HUD |
|---|---|---|---|---|---|---|
| 6 | Yes | — | — | — | — | — |
| 7 | Yes | — | — | — | — | — |
| 9 | — | — | No | — | — | — |
| 10 | — | — | No | — | — | — |
| 11 | — | — | No | — | — | — |
| 12 | — | — | No | — | — | — |

## Switching and media

| ID | Slot · card | Hot | Cold | Bad input clean | Exclusive gate | Removal | Format |
|---|---|---|---|---|---|---|---|
| 1 | — · — | — | — | Pass | Partial | Partial | — |
| 6 | — · — | — | Pass | — | — | — | — |
| 7 | S01 · CFexpress | — | Pass | Pass | — | — | — |
| 9 | — · Virtual card | — | Pass | — | — | — | — |
| 11 | — · Virtual card | — | Pass | — | — | — | — |

## Eye tracking and display

| ID | Manual eyes | Occlusion | Cold AF | Menu | Hot HUD | Cold HUD |
|---|---|---|---|---|---|---|
| 3 | — | — | — | — | — | Partial |
| 6 | Pass | Pass | Pass | — | — | Partial |
| 7 | — | — | Pass | — | — | Pass |
| 9 | — | — | — | Pass | — | — |
| 11 | — | — | — | Pass | — | — |

## What was tested

1. [Z50II two-pass loader](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8259442347) · 740/744/754 loader tests reject invalid input before writing and isolate partial writes until reload or cold boot. On camera, the loader started and the exclusive gate rejected an unknown busy state (−19, zero DRAM writes). Weight writes and field AF are pending.
2. [Z5II FurryKON](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8246810808) · Author reports real-world tracking on C1.20. The source submission and the camera loader are separate.
3. [Konestra-Z5II v0.6.0 RC3](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8252085203) · With V4.1 in S01, the contributor traced the delayed cold-boot HUD icon to the host OSD cache refresh. Field AF remains untested in this report.
4. [FurryKON exporter](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8246810808) · V4.1 weights checked offline. See the separate Konestra record for the cold-boot HUD test.
5. [Z6III community port](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8249023046) · Contributor reports field tracking with V3.3C. No inference about other versions.
6. [Z6III community port](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8249023046) · Cold attach and eye tests reported. HUD needs a redraw. A four-hour recording does not establish field AF or rollback.
7. [Fenestra Z6III ZSP2 v2 loader](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8304129434) · Native ZSP2 v2 loader verified on Z6III C2.01 (pcnnp754-v1): hot/cold load for S01.ZSP (V4.1) and S02.ZSP (custom gray8 PNG), runtime toggle/restore-all, Photo/Video and EVF/LCD switching, and ~0.5 s cold-boot LiveView HUD refresh via 0x40435914(0x022a) to 0x4042d1b8(). Cross-slot rename (S01 to S07) and custom payloads on 700/740/744/750 remain untested.
8. [ZSP2 prototype · QEMU 11.1.1](https://github.com/YCX81/z8-extended/issues/13#issuecomment-8093077140) · The prototype loaded the earlier V3.3C pack and restored the stock model when Airplane was selected. Its weights match the current V3.3C export, but its ID and header differ. This simulation covers only the earlier pack.
9. [ZSP2 prototype · QEMU 11.1.1](https://github.com/YCX81/expeed7-models/blob/4e1e784b81032da00bc84b8261336be518164df0/subjects/evidence/z8-c311-furrykon.md) · Stable ID 6fd05601, header CRC 265242eb. Photo menu load, stock restore and cold resume passed. Cancellation and a change of revision both kept the pack inactive.
10. [Host reader + RFC adapter](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/tests/test_subject_pack_export.py) · Offline ZSP2 export and readback only. The isolated ZSP2 has no RANK sidecar.
11. [ZSP2 prototype · QEMU 11.1.1](https://github.com/YCX81/expeed7-models/blob/4e1e784b81032da00bc84b8261336be518164df0/subjects/evidence/z8-c311-furrykon.md) · Stable ID 6fd05601, header CRC 8e806a22. Photo menu load, stock restore and cold resume passed. Cancellation and a change of revision both kept the pack inactive.
12. [Host reader + RFC adapter](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/tests/test_subject_pack_export.py) · Offline ZSP2 export and readback only. The isolated ZSP2 has no RANK sidecar.
