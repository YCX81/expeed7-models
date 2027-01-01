# Z8 C3.11 · FurryKON V3.3C and V4.1 · QEMU 11.1.1

**Simulation only · 仅仿真** · [Upstream export tests / 上游导出测试](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/tests/test_subject_pack_export.py)

The ZSP2 prototype used the native photo subject menu and a separate virtual card for each revision. Both packages use `ye602a.furrykon` (ID key `6fd05601`) and `pcnnp754-v1`. The SDK staged each with `--allow-degraded`. Each file matched the upstream export byte for byte.

ZSP2 原型通过原厂照片主体菜单选择模型，两版使用独立虚拟卡。两包共用主体 ID 和 754 布局，均通过 SDK 降级选项导出，文件与上游逐字节一致。

| Revision / 版本 | Parameter CRC32 / 参数 | Header CRC32 / 包头 | S01.ZSP SHA-256 |
|---|---|---|---|
| V3.3C | `0ecc1cda` | `265242eb` | `8ec86662ff40a48d0633aa155d73723d129554ff85b64c2edd5b4ebc8842077e` |
| V4.1 | `59fe7bc6` | `8e806a22` | `babe3088fc46a86a56e428ef82836b7c5737f41c756118c25286e7487a088c22` |

## Four sessions per revision · 每版四次独立启动

| Scenario / 场景 | V3.3C | V4.1 |
|---|---|---|
| Select S01, then Airplane / 选择 S01 后切回飞机 | Pass / 通过 | Pass / 通过 |
| Cold start with saved selection and identical package moved to S07 / 保留选择，同包移到 S07 冷启 | Resumed / 已恢复 | Resumed / 已恢复 |
| Cold start with the later cancellation record / 保留较新的取消记录冷启 | Inactive / 未启用 | Inactive / 未启用 |
| Cold start with saved selection and the other revision in S01 / 保留原选择，S01 换成另一版冷启 | V4.1 inactive / 未误载 | V3.3C inactive / 未误载 |

The selected and resumed model bodies each matched all 1,540,550 bytes reconstructed from the stock layout and the corresponding FP16 stream. Returning to Airplane restored all 1,540,736 bytes of the stock model. Cold starts used the selection records written during the menu test. The saved key matched both revisions, while the header CRC distinguished them. The two negative cases checked the inactive slot and disabled pack policy.

首次载入与冷启恢复时，分别按原厂布局和对应 FP16 参数重建模型主体，读回的 1,540,550 字节均一致。切回飞机后，原厂模型 1,540,736 字节全部还原。冷启使用菜单测试实际写出的选择记录。两版主体键相同，包头 CRC 不同。取消和换版两项均检查槽位未启用、包策略未生效。

**Scope / 范围** · These checks cover the prototype loader. The current packages remain Load-only / Degraded. The tests did not exercise BH-02d, the 2 px eye threshold, RANK installation, hardware rollback or field AF.

本次仅验证原型加载器，两个包仍为降级加载。未验证 BH-02d、2 px 眼部阈值、RANK 安装、实机回退或实拍追焦。
