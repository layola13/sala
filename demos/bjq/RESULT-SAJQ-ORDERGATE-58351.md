# RESULT-SAJQ-ORDERGATE-58351 sajq asm 有序度门控基数落地

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354（分支 sajq-seg1-53354，基线 7196e83 / main c7ffe3a）。
muse 58351 裁定有序度门控（57954 定价候选：order-sensitive radix gate）。

## 实施
pc>=4096 时以两段采样有序度（160/512 样本）+ lag64-cpl 判定基数准入，lmax<=36 分支，替代 cap24 的纯长度门；比较器与归并同口径。采样判定只影响选型不影响结果：两条路径对同一输入产出同一稳定序，门误判至多损失性能。

## 定价与确认（配对 CPU，eq 全 True）
- 三轮定价：price-58351.jsonl（md5 8da62aaa）、price2（50fab869）、price3（bb734598）
- confirm v2：near1-cp26-n5000 0.766（9/9）、shuf-cp26-n600 0.963（7/9）、dup 1.009（4/9，中性）、mixedlen 0.973（6/9）；有序形状无回归；归并路径采样开销在边界格约 1-3%（窗方差量级，已登记）

## 门禁（双后端对 bjq 真值）
- smoke 63/63；probes-58028 20/20；probes-57643 68/68；边界 31/31；57541 78/78；57385 162/162；keys 全过；verify 双后端 71 格 0 FAIL；gate 251 格 0 fails

## Hark 五项自检
1. 差分对照：全部探针与定价格对 live bjq 逐字节 diff，fails=0。
2. 三类反例：静默接受——near1（近序）格全等，门不误判结果；错译——dup（等键）与 mixedlen（混合长）格全等；误拒——pc<4096 回落原路径格全等。
3. 语料卫生：期望来自 live bjq 同窗运行；dup 中性与采样开销如实登记不主张胜利。
4. harness 入仓：price/confirm JSONL 与 gate 日志随本 RESULT 提交入 demos/bjq/。
5. 声称面探针：声称有序近序格省——near1-cp26 0.766（9/9）可证伪；声称乱序无大回退——shuf-cp26 0.963、dup 1.009；声称选型不影响结果——gate 251 格全等。

## 残差
采样开销边界格约 1-3%（窗方差）；解析地板与 str_cmp_span 长前缀仍为主要残差。
