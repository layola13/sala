# RESULT-SAJQ-ASMKEYS-57326 sajq asm keys-obj 残差定价

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354（分支 sajq-seg1-53354，基线 2d18923 / main bc61b4e）。
二进制：sajq（llvm）1c3cab34、sajq-asm 28631282、bjq（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq）。
本段只定价，不改代码。机器 load 12-14（共享机），故关键格用交错轮转复测（每轮三二进制轮流跑，min+med），日志 /tmp/keys-confirm-57326.log；第一轮全矩阵日志 /tmp/keys-price-57326.log。

## 残差现状（交错复测 min，keys|length）

| n | 键序 | llvm | asm | bjq | asm/bjq | asm/llvm |
|---|---|---|---|---|---|---|
| 50000 | numorder | 0.0219 | 0.2014 | 0.0229 | 8.8 | 9.2 |
| 50000 | lexsorted | 0.0178 | 0.1842 | 0.0201 | 9.2 | 10.3 |
| 50000 | shuffled | 0.0309 | 0.2622 | 0.0348 | 7.5 | 8.5 |
| 50000 | commonprefix(32) | 0.0445 | 0.3286 | 0.0507 | 6.5 | 7.4 |
| 100000 | numorder | 0.0382 | 0.3697 | 0.0459 | 8.1 | 9.7 |
| 100000 | shuffled | 0.0746 | 0.5422 | 0.0973 | 5.6 | 7.3 |
| 100000 | commonprefix(32) | 0.0866 | 0.7268 | 0.1084 | 6.7 | 8.4 |

全矩阵所有格三方输出 sha 全等（第一轮 out_eq=False 计数 0，复测全 True）。

## 四段拆解（asm，min；parse=length，建键=keys_unsorted|length-length，排序=keys|length-keys_unsorted|length，打印=keys-keys|length）

50k numorder：parse 0.0634 / 建键 0.0080 / 排序 0.1300（占 keys|length 64.6%）/ 打印 0.0188。
50k shuffled：parse 0.0672 / 建键 0.0070 / 排序 0.1880（71.7%）/ 打印 0.0345。
50k commonprefix：parse 0.1023 / 建键 0.0170 / 排序 0.2093（63.7%）/ 打印 0.0558。
100k shuffled：parse 0.1300 / 建键 0.0138 / 排序 0.3984（73.5%）/ 打印 0.0699（keys 0.6121）。
100k commonprefix：排序 0.5023（69.1%）。

对照段倍率（50k numorder）：排序段 asm 0.1300 对 llvm 0.0070（18.6 倍）；解析段 asm 0.0634 对 llvm 0.0124（5.1 倍）；建键段两后端均约 0.003-0.008。bjq 排序段在 numorder/lexsorted/commonprefix 约 0（0.0009/-0.0005/-0.0014），仅 shuffled 显形（0.0141），疑其对象存储在解析期保序、keys 近乎免费；sajq 无此结构，排序段全额支付。

缩放：asm 排序段 50k->100k numorder 0.130->0.228（1.75 倍），shuffled 0.188->0.398（2.1 倍），与 n log n 一致。残差是常数因子问题，不是超线性残留；57215 的 O(n log n) 修复在 asm 侧成立。

通用 sort 对照（第一轮）：字符串数组 sort|length 50k shuffled asm 0.7955，对 keys 排序段 0.188。keys 的 pair 排序比通用 cmp_values sort 便宜约 4 倍，残差不在 keys 专属路径，而在 sort_pair_idx 引擎本身在 asm 后端的计价。

## perf 归因（asm，keys|length，100k，20 次循环采样，函数族聚合）

shuffled：ld64 26.01% + str_cmp_span 15.36% + sort_pair_idx 本体 14.04% + scratch_get 8.99% + sd64 6.15% = 排序簇 70.55%。解析簇约 15%（region 3.58 / decode_run 3.17 / skip_ws 2.42 / parse_object 2.25 / parse_number 1.97 / dedupe_pairs 1.53）。
commonprefix：str_cmp_span 37.26%（32 字符公共前缀使字节循环逐比较全程扫描），排序簇合计 67.7%。
llvm shuffled：eval_keys 66.48%（排序与访问器全部内联），dedupe_pairs 8.38%。

结构读数：sort_pair_idx 每趟做约 n 次比较（每次 4 次 ld64 取 pair span + 1 次 str_cmp_span 调用）与 2n 次 scratch 拷贝（写 tmp + 整趟回写 idx），共 log2(n) 趟（50k 约 16 趟）。asm 后端 ld64/scratch_get/sd64 均为真实函数调用（合计 41.15%），llvm 侧全部内联。这解释了排序段 10-19 倍的后端倍率：不是算法差异，是每元素每趟的调用计价。

## 优化候选定价（按预期收益排序，均未实施，待 muse 裁定）

天花板：排序段清零时 asm keys|length 100k shuffled 由 0.5422 降至 keys_unsorted|length 水平 0.1438（对 bjq 比率 5.6 -> 1.5）。解析地板（asm 约 llvm 5 倍）是排序修完后的下一残差，本段不展开。

1. 热循环内联访问（sort_pair_idx 内 ld64/scratch_get/sd64 改 LOAD64_AT 式内联访存，eval_keys 已有此写法）：直击 perf 41.15% 的调用簇。预期排序段降 40-60%，keys|length 50k asm 约 0.20 -> 0.12-0.14。改动面：sort_pair_idx 一函数，语义不变，风险低。
2. 前缀 u64 快比：预计算每 pair 前 8 字节大端 u64（不足补 0），u64 不等即定序，相等回落 str_cmp_span（补 0 与真实 NUL 字节的歧义由回落保证正确）。短键（k{i} 形，八格口径）比较几乎全由 u64 决出：str_cmp_span 15.36% 与部分 ld64 可去。预期短键排序段再降 25-40%；32 字符公共前缀键无收益（前缀全等回落）。
3. ping-pong 双缓冲去回写：每趟交换 idx/tmp 角色，省整趟回写拷贝。预期排序段降 8-12%。与 1 可叠加，改动小。
4. 已序早退：排序前 O(n) 相邻检查，输入已序时跳过全部趟。lexsorted/commonprefix 输入排序段 -> 约 1/16；numorder/shuffled（八格口径）无收益。便宜，可作附带项。
5. 小 run 插入排序（w<16 段）：省约 4 趟归并的拷贝与比较，预期排序段降 10-15%，与 3 部分重叠。
6. 字节基数排序（LSD/MSD）：无比较、趟数约键长（短键约 6 趟对 16 趟），天花板最高（含公共前缀键），但改动面与稳定性论证最大，建议在 1+2 落地后按残差再裁。

组合预期（1+2+3，短键口径）：排序段 0.130 -> 约 0.045-0.065，keys|length 50k asm 约 0.115-0.135，对 bjq 比率 8.8 -> 约 5.0-5.9；100k shuffled 约 0.30-0.34，比率 5.6 -> 约 3.1-3.5。以上为按 perf 份额推算的预期值，非实测，实施段须同窗复测证伪。

## Hark 五项自检

1. 差分对照：全矩阵三方（llvm/asm/bjq）逐格 sha 全等，第一轮 out_eq=False 计数 0，交错复测全 True；计时结论只取输出等格。
2. 三类反例：静默接受——本段无代码改动，不产生新接受面；错译——定价探针含 lexsorted（证伪已序早退假设：asm 排序段仍全额 0.108）、commonprefix（证伪快比万能假设：str_cmp_span 升至 37.26%）、shuffled（合并路径最重）；误拒——100k 全格 rc=0 三方一致。
3. 语料卫生：期望与计时全部来自 live bjq 与双后端同窗运行，未抄当前行为；负载噪声以交错轮转 + min/med 双读数控制，负 delta 格（第一轮）已弃用并以复测为准。
4. harness 入仓：keys-price-57326.py、keys-confirm-57326.py、perf-agg-57326.py 随本 RESULT 提交入 demos/bjq/，可第三方复跑。
5. 声称面探针：声称排序段占 64-74%——四段拆解五键序两规模可证伪；声称调用簇 41%——perf 函数族聚合可复跑（/tmp/perf-asm-shuf.data）；声称缩放 n log n——50k/100k 两档排序段倍率 1.75-2.1；优化预期值明确标注为推算非实测。

## 附：walkobj 残差关闭

/tmp/walkobj-iso-57215.log：bjq TIMEOUT>600s，sajq 双后端 rc0 输出 54001。5086b41 closeout 的 GT-TIMEOUT 模型成立，depth-gate 两格 walk-obj-9000 确为 ewd 后期望过期，非 keys 回归。此残差关闭，不再补报。
