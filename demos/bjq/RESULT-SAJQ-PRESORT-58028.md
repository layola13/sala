# RESULT-SAJQ-PRESORT-58028 sajq asm 候选4 预排序早退落地

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354（分支 sajq-seg1-53354，基线 ba08196 / main eeb7c25）。
muse 58028 裁定候选 4 预排序早退（57954 定价天花板第一）。

## 实施
sort_pair_idx 在 pfx 预计算后做相邻对扫描，比较器与归并同口径（pfx u64 + str_cmp_span 回落）；输入非降序时跳过基数与归并，idx 恒等序即稳定序。乱序输入多付 O(n) 次相邻比较后走原路径。

## 门禁（双后端对 bjq 真值）
- probes-58028（20 格：已序/逆序/近序/长前缀已序/NUL/unicode/空/单/双/len17/24/65 已序、sort 已序与逆序数组）fails=0
- probes-57643 68/68、边界 31/31、57541 78/78、57385 162/162
- keys 探针全过；verify 双后端 71 格 0 FAIL

## 复测（taskset -c 7，ABBA 9 轮，高载窗取 min 比值，keys|length）
- lexsorted-50k：asm 0.3254 / bjq 0.0975 = 3.34
- lexsorted-100k：asm 0.6950 / bjq 0.1981 = 3.51
- shuffled-50k：asm 0.6053 / bjq 0.1982 = 3.05（早退扫描未伤乱序格）
- numorder-50k：3.89；commonprefix-sorted-50k：2.86
- 同窗对照：lexsorted asm 0.3254 对 shuffled 0.6053，已序路径省约 46%（排序段基本清零，残差为解析地板，与 57954 定价方向一致）
- 全部 out_eq True

## Hark 五项自检
1. 差分对照：全部探针与复测格对 live bjq 逐字节 diff，fails=0，计时只取 out_eq 格。
2. 三类反例：静默接受——逆序/近序输入不误触发早退（desc 与 nearly-sorted 格全等）；错译——NUL 键、unicode 键、长前缀已序格全等；误拒——空/单/双元素与 len65 已序格 rc 全等。
3. 语料卫生：期望来自 live bjq 同窗运行；高载窗只报比值与同窗相对差。
4. harness 入仓：probes-58028.py、reprice-58028.py 随本 RESULT 提交入 demos/bjq/。
5. 声称面探针：声称已序省排序段——lexsorted 对 shuffled 同窗 0.3254/0.6053 可证伪；声称乱序无回退——shuffled 比值 3.05 与 57385 的 100k shuffled 2.98 同量级；声称稳定性——恒等 idx 为输入序，dupvals 格全等。

## 残差
解析地板（asm 解析约 llvm 2.2-9.5 倍，57954 定价第二候选）仍在，待 muse 后续裁定；本段不展开。
