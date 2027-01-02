# Strategy submissions · 对焦策略

Review strategies separately from [data packs](../packs/). The proposed location for BH-02d is `bh-02d/`. The implementation and test vectors remain with [the author](https://github.com/ye602a/FurryKON/tree/e403232fb39aba075ba1ff0dc53ca0814b46c22c/strategies/bh-02d) until submitted.

Use the [frozen Eye Rev 3 header](https://github.com/YCX81/z8-extended/blob/6f3a1d7dd9ce2228d9a8e30794f2d892c7ca393d/docs/rfc/subject-service/include/e7_af_strategy_v0.h). Supply source without camera addresses, per-file licenses, input vectors, expected picks and reproducible host tests. For BH-02d cover S1–S8 and the S9 same-eye regression. In guard frames an explicit empty pick advances accepted state and suppresses default fallback. Test manual input, occlusion and parent isolation separately.

策略另开 PR，提交可读源码、逐文件许可、测试向量、主副眼预期和主机复测命令。BH-02d 需覆盖 S1–S9，含保护帧主动空选、手动切眼、遮挡及跨头隔离。机型负责坐标变换、能力协商、策略登记和写回。卡包不含可执行策略。
