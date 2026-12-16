# sajq 第三段性能备料十二：buf8 短 run 阈值守卫（弱/负结果）（53354）

日期：2026-12-15（25027）。基线 buf7（checkpoint 64970e5）。原型树 /media/vdb/xiaohuoji-work/sajq-buf8-proto-53354（sajq-asm-buf8、sajq-llvm-buf8，双后端构建 rc=0）。

## 改动

针对 buf7 的 esc 回归（转义高密度输入下 plain run 扫描开销超过整段追加收益），buf8 在 decode_run 的整段追加前加阈值守卫：plain run 长度小于 8 时回退 strs_byte 逐字节追加（cap 语义与整段路径逐格一致：cap 处截断并置 err 槽 34=5），大于等于 8 保持 strs_span 整段。单点补丁，扫描循环本身不变。

## 正确性门

- serdiff 238 格（基线 buf7）：reg_fails=0，par_fails=0，gt_fails=0，gt_known_cap=5。
- decode 探针 61 格（buf7 的 45 格 + run 长度 1-16 阈值边界与转义密度格）：reg_fails=0，par_fails=0，gt_diffs=14（既有 stderr 措辞差，与 buf7 同数）。
- op249：bjq_fails=0（jq_fails=22 既有口径差）。
- bench 15 格：14 格输出等 bjq；ints-reduce 双 rc=5 既有上限。

## 读数（min-of-9）

phase 窗（esc 纯解析对照为关键格）：

| 格 | buf5 | buf7 | buf8 | b8/b7 | b8/b5 |
|---|---|---|---|---|---|
| strs-empty(parse) | 1.4856 | 0.9975 | 0.9961 | 0.999 | 0.670 |
| esc-empty(parse) | 1.5128 | 2.1974 | 2.0163 | 0.918 | 1.333 |
| esc-tostring-len | 4.0831 | 4.8922 | 4.5842 | 0.937 | 1.123 |
| keys-empty(parse) | 3.1841 | 2.9865 | 3.1083 | 1.041 | 0.976 |
| objs-empty(parse) | 1.4184 | 1.5886 | 1.5035 | 0.946 | 1.060 |
| ints-empty(parse) | 0.6984 | 0.6000 | 0.7912 | 1.319 | 1.133 |

bench 窗（15 格，buf8/buf7）：strs 0.999、esc 1.024、keys 1.019、long 1.003、objs 0.997、deep 0.994、ints-ts 0.996、floats 1.054、ints-id 1.046、ints-empty 1.103、map-add 0.994、select 0.985、objs-map 0.962、keys-map 1.096、reduce 1.083；中位约 1.003。esc 格 bench 窗 buf8/buf5=1.197（buf7 为 1.227）。

原始日志：原型树 phase.log、bench.log、serdiff.log、decode-probes.log、op-buf8.log。

## 判定

buf8 不作为 esc 修复采用。证据：esc 双窗读数冲突（phase 窗 b8/b7=0.937、bench 窗 1.024），且两窗下 buf8 对 buf5 的 esc 差距仍为 1.12-1.20，阈值守卫至多部分回收且不可靠；对照格 ints-empty（与解码无关）两窗漂移达 1.10-1.32，说明本机窗间噪声约一成，小于此量级的单格比值不作 claim。机理判断：阈值守卫保留了扫描入场成本（每 run 仍先扫后判），esc 的 run 长度为 1 时扫描纯为开销；keys 短键 run 被阈值推回逐字节亦有小幅代价。buf9 改 peek 守卫：下一字节为终止类时单字节直 append、免扫描入场，run 长度大于等于 2 保持整段；esc 格以三窗复测下结论。buf7 仍为现行基线。

## 五项自查（用户 2026-12-09 规则）

1. 差分对照：验收期望由 bjq 现场产生，serdiff/decode 以 buf7 为回归基线逐格比对。
2. 三类反例：阈值边界格（run 长度 1、2、3、5、7、8、9、10、16 与转义密度格）覆盖静默接受（cap 钳制）、误译（阈值两侧 append 路径一致性）、误拒（长 run 整段格）；reg0/par0。
3. 语料卫生：期望来自 bjq 与 buf7 基线，未抄 buf8 行为；双窗冲突如实记录，未挑窗报数。
4. harness 入仓：seg3-buf8-serdiff.py、seg3-buf8-decode-probes.py、seg3-buf8-phase.py、seg3-buf8-bench.py、op-probes-buf8.py 随 checkpoint 入 demos/bjq。
5. claim 面清单：本段只 claim 阈值守卫的 esc 回收效果，结论为不成立/不可靠；其余格未宣称改善，对照格漂移已披露。

## 待裁不变

日期段或性能段正式划分；巨数截断/NUL 口径；入仓推送待 53391 放行（本 checkpoint 本地未推）；safd E2BIG；EXPAND 暂停。
