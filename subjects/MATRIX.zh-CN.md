# 机型兼容性

[English](MATRIX.md) · [投稿规范](CONTRIBUTING.zh-CN.md)

由机型配置与单项记录生成。横线表示尚未验证。其他加载器的实测结果不能证明 ZSP2 兼容性。当前没有开放实机部署。

## SDK 导出范围

| 机型配置 | 机身 | 固件 | 运行环境 | 输出 | 恢复方式 |
|---|---|---|---|---|---|
| [z50ii-c103](targets/z50ii-c103.json) | Z50II | C1.03 | Two-pass loader | 仅记录 | 冷启 |
| [z5ii-c120](targets/z5ii-c120.json) | Z5II | C1.20 | FurryKON card loader | 仅记录 | 未核实 |
| [z6iii-c201](targets/z6iii-c201.json) | Z6III | C2.01 | Community card loader | 仅记录 | 未核实 |
| [z8-c311](targets/z8-c311.json) | Z8 | C3.11 | ZSP2 prototype | 仅实验目录 | 未核实 |
| [z9-pending](targets/z9-pending.json) | Z9 | pending | pending | 仅记录 | 未核实 |

## 按版本核对验证结果

能力档只说明配套功能。每条记录均链接原始证据，实拍结论不跨版本继承。

| 编号 | 机型 | 主体 · 布局 | 版本 | 功能覆盖 | 离线 | 仿真 | 加载与回退 | 实拍追焦 |
|---|---|---|---|---|---|---|---|---|
| [1](records/z50ii-loader.json) | z50ii-c103 | loader.z8m1 · pcnnp754-v1 | v4.2.1 | — | 通过 | 通过 | — | — |
| [2](records/z5ii-v33c.json) | z5ii-c120 | ye602a.furrykon · pcnnp754-v1 | V3.3C | — | 通过 | — | — | 通过 |
| [3](records/z5ii-v41.json) | z5ii-c120 | ye602a.furrykon · pcnnp754-v1 | V4.1 | — | 通过 | — | — | — |
| [4](records/z6iii-v33c.json) | z6iii-c201 | ye602a.furrykon · pcnnp754-v1 | V3.3C | — | — | — | — | 通过 |
| [5](records/z6iii-v41.json) | z6iii-c201 | ye602a.furrykon · pcnnp754-v1 | V4.1 | — | — | — | 部分 | — |
| [6](records/z8-v33c.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V3.3C | Load-only / Degraded | 通过 | — | — | — |
| [7](records/z8-v41.json) | z8-c311 | ye602a.furrykon · pcnnp754-v1 | V4.1 | Load-only / Degraded | 通过 | — | — | — |

以下分表仅显示有细项记录的行。功能按上表中的具体运行环境记录。

## AF 功能记录

| ID | BH-02d | 2 px | RANK | Top-32 | ROI | HUD |
|---|---|---|---|---|---|---|
| 5 | 有 | — | — | — | — | — |
| 6 | — | — | 无 | — | — | — |
| 7 | — | — | 无 | — | — | — |

## 切换与介质

| 编号 | 卡槽 · 介质 | 热切 | 冷启挂载 | 坏输入无污染 | 独占门控 | 拔卡 | 格式化 |
|---|---|---|---|---|---|---|---|
| 1 | — · — | — | — | 通过 | 部分 | 部分 | — |
| 5 | — · — | — | 通过 | — | — | — | — |

## 眼部追踪与显示

| 编号 | 手动切眼 | 遮挡防重叠 | 冷启侦测 | 菜单 | 热切图标 | 冷启图标 |
|---|---|---|---|---|---|---|
| 5 | 通过 | 通过 | 通过 | — | — | 部分 |

## 证据与边界

1. [Z50II two-pass loader](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8247350411) · 仅为 740/744/754 加载器测试。校验失败不写入，部分写入后隔离，需成功重载或冷启恢复。实机待测。
2. [Z5II FurryKON](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8246810808) · 作者报告 C1.20 已实拍追焦。投稿数据与机身加载器分开验证。
3. [FurryKON exporter](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8246810808) · 权重离线核对通过。Z5II 另有冷启图标延迟报告，未明确对应权重版本。
4. [Z6III community port](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8249023046) · 贡献者报告 V3.3C 已实拍追焦。此记录只对应该版本。
5. [Z6III community port](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8249023046) · 报告已完成冷启挂载和基础双眼与遮挡验证。图标仍需重绘。四小时连录不能证明实拍合焦或回退。
6. [Host reader + RFC adapter](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/tests/test_subject_pack_export.py) · 仅离线导出并回读 ZSP2。单文件没有安装 RANK 标定。
7. [Host reader + RFC adapter](https://github.com/ye602a/FurryKON/blob/e403232fb39aba075ba1ff0dc53ca0814b46c22c/tests/test_subject_pack_export.py) · 仅离线导出并回读 ZSP2。单文件没有安装 RANK 标定。
