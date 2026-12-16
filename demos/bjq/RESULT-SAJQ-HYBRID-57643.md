# RESULT-SAJQ-HYBRID-57643 — sajq v3 混合选型（muse 57643 裁 b）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354（分支 sajq-seg1-53354，基线 7773c8c = 57541 v2 checkpoint）。
结论先行：正确性门禁全绿；同窗对照三窗显示混合选型在短键与 17–24 字节键上成立，但发现反例格——乱序长公共前缀（lmax 37/60）基数路径慢于归并 1.18/1.44 倍。按裁定口径（lmax>16 走基数）落地会带入该回归，故先 checkpoint 提交分支并报 muse 复裁选型上限，未合并 sala main。

## 实施

sort_pair_idx 基数启用条件由 pc>=512 且 lmax<=64 改为 pc>=512 且 17<=lmax<=64（sajq.sla diff +8/-4，注释同步）。短键（lmax<=16）与超长键走 57385 归并路径。双后端构建 rc=0（SA_SLA/SA_NATIVE=/media/vdb/cb-seg94-land/zig-out/bin/sa）：sajq md5 5592d3bf674f99cea59f77b52fd7989c，sajq-asm md5 437d890e1c6999d5087b3db73784f16d（build-57643-llvm/asm.log）。对照基线：prev = 57385 归并版 sajq-asm-prev-57541，v2 = 57541 基数版 sajq-asm-v2-57643（md5 3e378374，与 57541 RESULT 一致）。

## 门禁（全 RC=0）

- probes-57643.py（本段新探针）：TOTAL 68 FAILS 0。覆盖 lmax16/17、pc511/512 双边界、单长键触发、cp16/17/32、NUL17、len64/65、cmp_values 双边界。
- probes-57541.py：TOTAL 78 FAILS 0。
- probes-57385.py：TOTAL 162 FAILS 0。
- keys-probe-57215.py：cells=37 fails=0。
- verify.py（BJQ_BIN 指定）：sajq-asm 71 cells, 0 FAIL。
- 八格 bench-57643.log：out_eq 全 True；keys-obj50k asm 0.5110s / bjq 4.365 比。

## 同窗对照（min-of-7 轮转，共享机 load 11–26）

keys-confirm-57643 两窗 v3/prev（v3/v2 见日志）：

| 格 | 窗1 | 窗2 |
|---|---|---|
| numorder50k 短键 | 0.872 | 0.798 |
| shuffled50k 短键 | 1.018 | 0.861 |
| shuffled100k 短键 | 1.066 | 0.829 |
| commonprefix50k（乱序） | 1.160 | 1.361 |
| len16 | 0.827 | 1.007 |
| len17 | 0.928 | 0.868 |
| len24 | 0.847 | 0.992 |
| keys numorder50k | 0.816 | 0.737 |

八格几何均值窗1 约 0.935、窗2 约 0.916；除 commonprefix 乱序格外其余格 v3 不慢于 prev（短键与 prev 同归并路径，差值为窗噪声与二进制布局）。

commonprefix 专项（cp-confirm-57643.py，min-of-11，load 7–23）：

| 格 | prev | v2 | v3 | v3/prev |
|---|---|---|---|---|
| cp32-num（lmax37 顺序） | 2.0070 | 1.4013 | 1.4029 | 0.699 |
| cp32-shuf（lmax37 乱序） | 2.3834 | 2.6004 | 2.8063 | 1.177 |
| cp60-shuf（lmax60 乱序） | 3.2158 | 4.7998 | 4.6176 | 1.436 |
| cp17-shuf（lmax17 乱序） | 1.6930 | 1.6242 | 1.3995 | 0.827 |
| len24-shuf（lmax24 乱序） | 2.0722 | 2.3175 | 2.1189 | 1.023 |

全部格 out_eq=True（五二进制 stdout sha 一致）。机理：基数每趟计数扫描按 idx 随机访问键跨度，趟数随 lmax 增长；乱序长前缀下随机访问成本压过归并的逐字节比较成本，lmax 17→0.83、24→1.02、37→1.18、60→1.44 单调变慢。顺序输入时 idx 与内存布局相关，基数计数扫描近顺序访问，cp32-num 基数胜 0.699（复现 57541 两窗 0.684/0.842）。57541 的 commonprefix 胜势证据为顺序格，乱序格为本段新探针发现的反例。

## Hark 五项自查

1. 差分对照：68+78+162+37 探针与 verify 71 均以 bjq（verify 另含 jq）为 ground truth 双后端差分；confirm 每格多二进制 stdout sha 一致才记 out_eq。
2. 三类反例：静默接受——lmax16/17 与 pc511/512 双阈值格、单长键触发格；误译——NUL17、cp16/17/32、len64/65、cmp_values lmax16/17 大对象；误拒——容量守卫与 pc 边界格。性能反例：cp32/60 乱序格（本段发现，见上）。
3. 语料卫生：正例期望全部由 bjq/jq 现场判定，未抄当前行为入基线。
4. harness 在仓内：probes-57643.py、keys-confirm-57643.py、cp-confirm-57643.py 均在 demos/bjq/ 并随 checkpoint 提交；复现顺序即 build.py llvm/asm、探针、verify（BJQ_BIN）、confirm、cp-confirm、bench-57541.py。
5. claim 表面：本段 claim 为混合选型保住长前缀胜势并去掉短键微负。逐项探针即三窗对照：短键与 len17/24 格 claim 成立；长前缀乱序格 claim 不成立（1.18/1.44），故不按原口径直接落地，如实报裁。

## 处置与请裁

- v3 已 checkpoint 提交 sajq-seg1-53354 并推送分支（提交号见 muse 报告），未合并 sala main（main 仍 8d90e0d）。
- 请 muse 复裁选型：(a) 按 57643 原口径落地（17<=lmax<=64 基数），登记 cp 乱序回归 1.18/1.44 为残差；(b) v3b 收紧上限为 17<=lmax<=24 基数、lmax>24 归并——预期无回归格（17→0.83、24→1.02），代价是 cp32 顺序格回到归并（放弃 0.699 胜势）；(c) 放弃候选 6，保留 57385 归并版。
- 若裁 (b)：改条件一处、复跑门禁与 cp 专项、落地回读，一轮内可完成。
- 残差登记：三窗均在 load 7–26 共享窗，单格读数噪声约 ±15%；cp 乱序随 lmax 单调变慢的趋势三格一致，非单窗噪声。通道侧 27->board 出口自 01:17 起间歇超时，报告送达以回显为准。
