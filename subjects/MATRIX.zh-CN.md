# 机型兼容性

[English](MATRIX.md) · [投稿规范](CONTRIBUTING.zh-CN.md)

由机型配置与单项记录生成。横线表示尚未验证。其他加载器的实测结果不能证明 ZSP2 兼容性。当前没有开放实机部署。

## SDK 导出范围

恢复方式描述加载器的设计。各版本的“实机加载与回退”只记录机身测试，模拟器结果单列。

| 机型配置 | 机身 | 固件 | 运行环境 | 输出 | 恢复方式 | 证据 |
|---|---|---|---|---|---|---|
| [z50ii-c103](targets/z50ii-c103.json) | Z50II | C1.03 | Two-pass loader | 仅记录 | 冷启 | [来源](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8247350411) |
| [z5ii-c120](targets/z5ii-c120.json) | Z5II | C1.20 | FurryKON card loader | 仅记录 | 冷启 | [来源](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8252085203) |
| [z6iii-c201](targets/z6iii-c201.json) | Z6III | C2.01 | Community card loader | 仅实验目录 | 运行时 | [来源](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8304129434) |
| [z8-c311](targets/z8-c311.json) | Z8 | C3.11 | ZSP2 prototype | 仅实验目录 | 运行时 | [来源](https://github.com/YCX81/z8-extended/issues/13#issuecomment-8093077140) |
| [z9-pending](targets/z9-pending.json) | Z9 | pending | pending | 仅记录 | 未核实 | [来源](https://github.com/YCX81/expeed7-models/issues/7) |

## 按版本核对验证结果

能力档只说明配套功能。每条记录均链接原始证据，实拍结论不跨版本继承。

| 编号 | 机型 | 主体 · 布局 | 版本 | 运行环境 | 功能覆盖 | 离线 | 仿真 | 实机加载与回退 | 实拍追焦 |
|---|---|---|---|---|---|---|---|---|---|
| [1](records/z50ii-loader.json) | z50ii-c103 | loader.z8m1 · pcnnp754-v1 | v4.2.1 | Z50II two-pass loader | — | 通过 | 通过 | — | — |
| [2](records/z5ii-v33c.json) | z5ii-c120 | ye602a.furrykon · pcnnp754-v1 | V3.3C | Z5II FurryKON | — | 通过 | — | — | 通过 |
| [3](records/z5ii-v41-osd.json) | z5ii-c120 | ye602a.furrykon · pcnnp754-v1 | V4.1 | Konestra-Z5II v0.6.0 RC3 | — | — | — | — | — |
| [4](records/z5ii-v41.json) | z5ii-c120 | ye602a.furrykon · pcnnp754-v1 | V4.1 | FurryKON exporter | — | 通过 | — | — | — |
| [5](records/z6iii-v33c.json) | z6iii-c201 | ye602a.furrykon · pcnnp754-v1 | V3.3C | Z6III community port | — | — | — | — | 通过 |
| [6](records/z6iii-v41.json) | z6iii-c201 | ye602a.furrykon · pcnnp754-v1 | V4.1 | Z6III community port | — | — | — | 部分 | — |
| [7](records/z6iii-zsp2-v41.json) | z6iii-c201 | ye602a.furrykon · pcnnp754-v1 | V4.1 | Fenestra Z6III ZSP2 v2 loader | — | 通过 | — | 通过 | — |
| [8](records/z8-v33c-prototype.json) | z8-c311 | ye602a.furrykon.v33c.zsp2 · pcnnp754-v1 | V3.3C | ZSP2 prototype · QEMU 11.1.1 | — | — | 通过 | — | — |
| [9](records/z8-v33c-qemu.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V3.3C | ZSP2 prototype · QEMU 11.1.1 | Load-only / Degraded | — | 通过 | — | — |
| [10](records/z8-v33c.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V3.3C | Host reader + RFC adapter | Load-only / Degraded | 通过 | — | — | — |
| [11](records/z8-v41-qemu.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V4.1 | ZSP2 prototype · QEMU 11.1.1 | Load-only / Degraded | — | 通过 | — | — |
| [12](records/z8-v41.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V4.1 | Host reader + RFC adapter | Load-only / Degraded | 通过 | — | — | — |

以下分表仅显示有细项记录的行。功能按上表中的具体运行环境记录。

## AF 功能记录

| ID | BH-02d | 2 px | RANK | Top-32 | ROI | HUD |
|---|---|---|---|---|---|---|
| 6 | 有 | — | — | — | — | — |
| 7 | 有 | — | — | — | — | — |
| 9 | — | — | 无 | — | — | — |
| 10 | — | — | 无 | — | — | — |
| 11 | — | — | 无 | — | — | — |
| 12 | — | — | 无 | — | — | — |

## 切换与介质

| 编号 | 卡槽 · 介质 | 热切 | 冷启挂载 | 坏输入无污染 | 独占门控 | 拔卡 | 格式化 |
|---|---|---|---|---|---|---|---|
| 1 | — · — | — | — | 通过 | 部分 | 部分 | — |
| 6 | — · — | — | 通过 | — | — | — | — |
| 7 | S01 · CFexpress | — | 通过 | 通过 | — | — | — |
| 9 | — · Virtual card | — | 通过 | — | — | — | — |
| 11 | — · Virtual card | — | 通过 | — | — | — | — |

## 眼部追踪与显示

| 编号 | 手动切眼 | 遮挡防重叠 | 冷启侦测 | 菜单 | 热切图标 | 冷启图标 |
|---|---|---|---|---|---|---|
| 3 | — | — | — | — | — | 部分 |
| 6 | 通过 | 通过 | 通过 | — | — | 部分 |
| 7 | — | — | 通过 | — | — | 通过 |
| 9 | — | — | — | 通过 | — | — |
| 11 | — | — | — | 通过 | — | — |

## 证据与边界

1. [Z50II two-pass loader](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8259442347) · 740/744/754 加载器测试中，校验失败不写入，部分写入后隔离至成功重载或冷启。实机已验证加载器启动，独占门控在忙闲状态未知时拒绝写入（返回 -19，DRAM 写入 0 字节）。权重写入和实拍追焦待测。
2. [Z5II FurryKON](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8246810808) · 作者报告 C1.20 已实拍追焦。投稿数据与机身加载器分开验证。
3. [Konestra-Z5II v0.6.0 RC3](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8252085203) · S01 使用 V4.1。贡献者将冷启图标延迟定位到宿主 OSD 缓存刷新。本次报告未验证实拍追焦。
4. [FurryKON exporter](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8246810808) · V4.1 权重离线核对通过。冷启图标测试单独记录在 Konestra 条目中。
5. [Z6III community port](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8249023046) · 贡献者报告 V3.3C 已实拍追焦。此记录只对应该版本。
6. [Z6III community port](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8249023046) · 报告已完成冷启挂载和基础双眼与遮挡验证。图标仍需重绘。四小时连录不能证明实拍合焦或回退。
7. [Fenestra Z6III ZSP2 v2 loader](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8304129434) · Z6III C2.01 原生 ZSP2 v2 加载器实机通过（pcnnp754-v1）：S01.ZSP（V4.1）与 S02.ZSP（自定义 gray8 PNG）热/冷启、运行时开关与恢复全部原厂、拍照/视频及 EVF/LCD 切换均通过；冷启约 0.5 秒自动刷新 LiveView 图标（0x40435914(0x022a) 至 0x4042d1b8()）。S01 改名 S07 跨槽位与 700/740/744/750 自定义权重推理尚未实测。
8. [ZSP2 prototype · QEMU 11.1.1](https://github.com/YCX81/z8-extended/issues/13#issuecomment-8093077140) · 原型加载旧版 V3.3C 包后，选回“飞机”恢复原厂模型。旧包与当前 V3.3C 导出的权重相同，主体 ID 和包头不同。仿真结论仅适用于旧包。
9. [ZSP2 prototype · QEMU 11.1.1](https://github.com/YCX81/expeed7-models/blob/4e1e784b81032da00bc84b8261336be518164df0/subjects/evidence/z8-c311-furrykon.md) · 稳定 ID 6fd05601，包头 CRC 265242eb。照片菜单载入、恢复原厂、冷启重选通过。取消选择或换版后冷启均未误载。
10. [Host reader + RFC adapter](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/tests/test_subject_pack_export.py) · 仅离线导出并回读 ZSP2。单文件没有安装 RANK 标定。
11. [ZSP2 prototype · QEMU 11.1.1](https://github.com/YCX81/expeed7-models/blob/4e1e784b81032da00bc84b8261336be518164df0/subjects/evidence/z8-c311-furrykon.md) · 稳定 ID 6fd05601，包头 CRC 8e806a22。照片菜单载入、恢复原厂、冷启重选通过。取消选择或换版后冷启均未误载。
12. [Host reader + RFC adapter](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/tests/test_subject_pack_export.py) · 仅离线导出并回读 ZSP2。单文件没有安装 RANK 标定。
