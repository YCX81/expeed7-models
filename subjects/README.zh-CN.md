# 社区主体模型库

[English](README.md) · [机型兼容性](MATRIX.zh-CN.md) · [投稿规范](CONTRIBUTING.zh-CN.md) · [SDK](sdk/README.md) · [RFC v0.2](https://github.com/YCX81/z8-extended/tree/6f3a1d7dd9ce2228d9a8e30794f2d892c7ca393d/docs/rfc/subject-service) · [#7](https://github.com/YCX81/expeed7-models/issues/7)

**第一版预览，支持离线处理和实验目录导出。** 作者维护一个稳定主体 ID，各机型按已验证的布局和功能选择数据。机身还需相应的加载器与 AF 适配。原厂固件无法直接使用这些文件。

| 想做什么 | 从哪里开始 |
|---|---|
| 提交主体 | [数据目录](packs/) 和 [模板](templates/) |
| 适配机型 | [机型配置](targets/) 和 [验证记录](records/) |
| 接入对焦策略 | [策略评审](strategies/) |
| 更新权重 | [标定配对表](templates/rank-pairs.json) 和主机读取测试 |

### 从零运行 SDK

在仓库根目录使用 Python 3.10 以上版本和 Clang。输出目录需尚不存在。首个正式参考包留给原作者投稿。示例会生成合成参数，仅用于验证工作流。

```sh
python3 -m pip install -r subjects/requirements.txt
python3 subjects/catalog.py list
python3 subjects/catalog.py check
python3 subjects/tests/demo.py demo-input
python3 subjects/catalog.py build --pack demo-input --out demo-output
sh subjects/tests/run.sh
```

`demo-output/manifest.json` 记录包摘要、参数 CRC、主体 ID 和各项长度。主机测试包位于 `demo-output/packages/S01.ZSP`。请勿把合成样本装入相机。

### 核对 FurryKON 导出结果

将 `PACK` 设为 [上游导出目录](https://github.com/ye602a/FurryKON/tree/e403232fb39aba075ba1ff0dc53ca0814b46c22c) 的本地路径。最后一条命令仅用于 Z8 原型的**降级加载测试**，可能左右眼跳动或中远景丢眼，不建议实拍。工具只写指定的新目录，无需连接相机、操作存储卡或写入 NAND。

```sh
python3 subjects/catalog.py check --pack "$PACK"
python3 subjects/catalog.py build --pack "$PACK" --out review-output
python3 subjects/catalog.py export --target z8-c311 --allow-degraded --pack "$PACK" --out lab-output
```

若上游附带 `S01.ZSP`，SDK 会逐字节比对。原生图标和声明式标定仍随投稿保留，输出到独立的 `review/`。ZSP2 v2 的字节格式不变。工具不会安装 RANK 或 AF 代码。仅记录证据的机型无法导出卡目录。详见[验证边界](MATRIX.zh-CN.md)。

Z8 C3.11 原型切回“飞机”时，在运行中从 ROM 恢复原厂模型。冷启动可能重新应用卡上记忆的选择。[机内存储实验](https://github.com/YCX81/expeed7-models/issues/7#issuecomment-8246932465)只说明可选的资源来源。ZSP2 v2 从卡读取，机内可写副本不作为原厂恢复源。

主机工具与 C 头文件按各自的 [GPL-3.0-only](sdk/GPL-3.0-only.txt) 声明使用。资产授权见[仓库声明](../NOTICE.md)及各项投稿的来源记录。
