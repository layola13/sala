# sajq 第三段性能备料十一：buf7 decode_run 普通字节整段化（53354）

日期：2026-12-15（25027）。基线 buf5（checkpoint 8a7d074；buf6 选择性内联负结果 4f1b78c 不采用）。原型树 /media/vdb/xiaohuoji-work/sajq-buf7-proto-53354（sajq-asm-buf7、sajq-llvm-buf7，双后端构建 rc=0）。读数口径说明：phase.log 与 bench.log 中列名 buf6 实为 buf7 二进制（脚本变量沿用 buf6 名、指向 buf7 路径），本文件统一记 buf7。

## 改动

buf6 相位定位结论：与 bjq 的绝对差距以解析相位最大，decode_run 逐字节 strs_byte 是主成本。buf7 在 buf5 基础上改 JSON 字符串解码：普通字节段先扫描 plain run 再 strs_span 批量追加；cap 边界按逐字节语义钳制（只追加 cap 内前缀并置 err 槽 34=5，与逐字节版逐格一致）；UTF-8 多字节段同样整段追加。过滤器字符串 fstrs 路径不变（不在本段 claim 面内）。

## 正确性门

- serdiff 238 格：reg_fails=0（对 buf5 逐格一致），par_fails=0，gt_fails=0，gt_known_cap=5（既有 cap 口径）。
- op249：bjq_fails=0。
- decode 反例探针 45 格（seg3-buf7-decode-probes.py）：reg0/par0，覆盖转义边界、控制字节、UTF-8 非法序列、代理对、插值、长串与 cap 边界；14 格 GT 差异为既有 stderr 措辞差，buf7 与 buf5 逐字节一致。
- bench 15 格：14 格输出等 bjq；ints-reduce 500k buf5/buf7 同报 rc=5（bjq rc=0，既有上限非回归，bench 脚本按 rc=0 判 eq 故标 DIFF）。

## 相位读数（min-of-9，empty 纯解析对照）

| 格 | bjq | buf5 | buf7 | b7/b5 |
|---|---|---|---|---|
| strs-empty(parse) | 0.2221 | 1.5067 | 1.0021 | 0.665 |
| strs-tostring-len | 0.4893 | 2.5895 | 2.0953 | 0.809 |
| keys-empty(parse) | 0.8873 | 3.1247 | 2.8911 | 0.925 |
| keys-tostring-len | 1.2963 | 4.8163 | 4.6846 | 0.973 |
| objs-empty(parse) | 0.8035 | 1.4814 | 1.5024 | 1.014 |
| objs-tostring-len | 0.9858 | 2.2945 | 2.3995 | 1.046 |
| ints-empty(parse) | 0.1901 | 0.7212 | 0.7256 | 1.006 |
| ints-tostring-len | 0.2158 | 1.2138 | 1.3147 | 1.083 |

## bench 15 格（min-of-9，同窗，buf7/buf5）

| 格 | b7/b5 | b7/b4 | b7/bjq |
|---|---|---|---|
| strs-tostring-len | 0.773 | 0.804 | 3.98 |
| esc-tostring-len | 1.227 | 1.144 | 3.28 |
| keys-tostring-len | 0.920 | 0.919 | 3.49 |
| long-tostring-len | 0.743 | 0.725 | 5.41 |
| objs-tostring-len | 1.032 | 1.077 | 2.65 |
| deep-tostring-len | 1.042 | 0.997 | 1.13 |
| ints-tostring-len | 0.930 | 0.877 | 6.52 |
| floats-tostring-len | 1.015 | 1.008 | 5.89 |
| ints-id-compact | 1.012 | 0.926 | 13.15 |
| ints-empty | 0.979 | 0.997 | 3.51 |
| ints-map-add | 0.971 | 0.887 | 7.81 |
| ints-select-sum | 0.994 | 0.897 | 7.44 |
| objs-map-ab | 1.004 | 0.927 | 2.84 |
| keys-map-alpha | 0.920 | 0.886 | 16.34 |
| ints-reduce | 0.950 | 0.911 | 1.71 |

中位 b7/b5=0.979。原始日志：原型树 phase.log、bench.log、serdiff.log、op-buf7.log、decode-probes.log。

## 判定

buf7 采用为新基线：字符串解析相位真收益（strs 纯解析 -33%、long -26%、keys -8%，长普通段收益最大），与改动预期一致。明确反例：esc 格 +23% 回归——转义高密度输入下 plain run 扫描的终止符查找开销超过整段追加收益；objs/deep +3-4% 为短字符串整段开销，量级小。buf8 候选：扫描快速放弃（连续短 run 后回退逐字节路径）以回收 esc 格，同时保留长段收益。剩余主差距不在解码：求值相位（keys-map-alpha 16.3x vs bjq）、数字解析（ints-empty 3.5x）、序列化（ints-id-compact 13.2x）为后续杠杆排序依据。以上为备料判定，正式段落划分待 muse 裁决。

## 五项自查（用户 2026-12-09 规则）

1. 差分对照：全部验收期望由 bjq 现场运行产生（bench/phase 脚本内 bjq 同窗对照），serdiff 以 buf5 为回归基线逐格比对，未用作者预期当裁判。
2. 三类反例：静默接受探针（cap 边界钳制、非法 UTF-8、控制字节格）、误译探针（转义边界、代理对、插值格与 buf5 逐字节一致性）、误拒探针（长串、合法多字节段格）均在 45 格 decode 探针内，reg0/par0。
3. 语料卫生：期望输出全部来自 bjq 现场或 buf5 既有基线，未把 buf7 当前行为抄入基线；esc 回归如实记录未修语料。
4. harness 入仓：seg3-buf7-bench.py、seg3-buf7-phase.py、seg3-buf7-serdiff.py、seg3-buf7-decode-probes.py、op-probes-buf7.py 随 checkpoint 入 demos/bjq，可第三方复现（需 BJQ_BIN 指向 bjq 0.1.1）。
5. claim 面清单：本段只 claim decode_run 普通段整段化；fstrs 过滤器字符串路径、数字解析、求值结构明确不在 claim 面，各有对应格读数但未宣称改善。

## 待裁不变

日期段或性能段正式划分；巨数截断/NUL 口径；入仓推送待 53391 放行（本 checkpoint 本地未推）；safd E2BIG；EXPAND 暂停。
