# 提交主体或机型验证记录

[English](CONTRIBUTING.md) · [模型库](README.zh-CN.md) · [兼容性表](MATRIX.zh-CN.md) · [字段说明](templates/README.md)

### 1. 确定稳定 ID

使用 `author.subject` 这样的命名空间。更新权重时保持 ID 不变，版本写入 `SOURCE.JSON`。单布局目录为 `packs/<id>/`。支持多布局时，所有布局都移到 `packs/<id>/variants/<template>/`，每个目录提交完整数据。用 `author.subject@pcnnp754-v1` 指定布局。同一次导出只能选用同一 ID 的一个布局。744 实验结果与 754 分开登记。

### 2. 准备数据

在仓库根目录执行第一条命令。补齐权重、图标并编辑主体和对焦配置，再执行第二条。将输出的摘要填入 `SOURCE.JSON` 对应分组，补齐来源和授权后运行检查及构建。

```sh
python3 subjects/catalog.py init author.subject --template pcnnp754-v1
python3 subjects/catalog.py hashes subjects/packs/author.subject
python3 subjects/catalog.py check
python3 subjects/catalog.py build --out candidate author.subject
```

外部导出器可以先运行 `hashes <目录>`，再创建 [`SOURCE.JSON`](templates/SOURCE.JSON)。该命令只输出摘要，不写文件。执行 `check`、`build` 或 `export` 前必须补齐来源文件。

含 `RANK.JSON` 的包，先按主体 ID、布局和 `rank_curves.sha256` 在 [`templates/rank-pairs.json`](templates/rank-pairs.json) 中找到对应标定。再核对同一条权重记录中的 `parameter_crc` 和 `sha256`，分别对应摘要输出中的 `weights.weights_crc32` 和 `weights.weights_sha256`。

已有兼容的 Z8M1 时，第一条命令可加 `--model path/to/model.bin`。工具核对容器、模板和固定图后只提取参数。已有匹配模板的 FP16 流也可直接提供。

| 文件 | 投稿要求 |
|---|---|
| SUBJECT.JSON | 稳定 ID、布局、显示名称，可选部位映射与能力列表 |
| FOCUS.JSON | 场景、风格及四个布尔选项 |
| WEIGHTS.F16 | 按模板物理顺序排列的小端 FP16 参数 |
| ICON.PNG | 静态 PNG，建议 32×32 单色，保留可辨别的前景和背景 |
| SOURCE.JSON | 版本、各资产作者、公开来源、许可、改动和摘要 |
| RANK.JSON | 仅用于声明且已登记的标定配对。保持原文件 LF 字节 |
| icons/native/ | 可选，按用途命名的 PNG，逐张登记摘要 |

如有附加授权，请随附相应条款。每项资产单独核对权限。请勿提交固件、原厂标定表、其他二进制程序、脚本、凭据、个人影像或人脸注册信息。生成的 ZSP 和导出清单留在本地。仅外部 `--pack` 目录允许附带 `S01.ZSP` 进行逐字节比较。

### 3. 分开提交

- **数据 PR** 说明训练来源、独立测试集、失效场景和相对上一版的变化。涉及 744 性能评测时，一并报告 Idle（800/801）与 AF-ON（600/400）的负样本净帧率和样本量。附检查摘要。V3.3C 基线和 V4.1 权重更新分两次提交。
- **策略 PR** 遵循[策略清单](strategies/)，代码单独编入受信任项目。
- **机型或验证 PR** 参考[机型配置](targets/)与[验证记录](records/)，注明固件、运行环境、卡槽、介质、权重版本、加载方式、内存限制、隔离与恢复方式，附公开证据。未测字段保留未知。冷启侦测生效和 HUD 刷新分别记录。只附脱敏摘要。

新权重复用已有 `RANK.JSON` 时，若配对尚未登记，请在同一个权重更新 PR 中向 [`templates/rank-pairs.json`](templates/rank-pairs.json) 对应的 `weights` 数组追加新条目，保留旧条目并附上配对证据。曲线本身有改动时单独评审。

机型配置中的 `recovery` 描述加载器恢复机制。仅按实际测试的版本和运行环境填写 `load_rollback`。如果只知道支持冷启恢复，加载与回退仍留作未验证。

修改机型或证据后重新生成两份矩阵。

```sh
python3 subjects/catalog.py matrix --write
sh subjects/tests/run.sh
```

评审时逐项核对署名、授权、证据和能力范围。主机测试通过后，机身表现仍需单独验证。
