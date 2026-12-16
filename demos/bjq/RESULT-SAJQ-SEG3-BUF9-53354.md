# sajq 第三段性能备料十三：buf9 下一字节预看（采用）（53354）

日期：2026-12-15（25027）。基线 buf8（checkpoint e615fae）。原型树 /media/vdb/xiaohuoji-work/sajq-buf9-proto-53354（sajq-llvm-buf9、sajq-asm-buf9，双后端构建 rc=0）。派单 muse 54353（buf9 收尾后开日期段）。

## 改动

buf8 的短 run 阈值守卫在 esc 格双窗不一致（回升不可靠）。buf9 改为在 decode_run 扫描前预看下一字节：下一字节为特殊字节（<32、>=128、引号 34、反斜杠 92）时直接 strs_byte 单字节追加并继续，不启动注定短命的 span 扫描；span 路径恢复无条件整段（删除 run_n<8 回退循环）。cap 语义与 buf8 逐格一致（截断并置 err 槽 34=5）。与 buf8 的 diff 共 23 行，单点改动。

## 正确性门（五项自检口径）

- 差分对照（ground truth = bjq 与 buf7/buf8 基线双后端）：serdiff 238 格 reg_fails=0、par_fails=0、gt_fails=0、gt_known_cap=5；decode 探针 69 格 reg_fails=0、par_fails=0、gt_diffs=14（既有 stderr 措辞差，与 buf8 同数）；op249 双后端 bjq_fails=0（jq_fails=22 既有口径差）。
- 反例三类：静默接受——decode 探针含阈值边界与转义密度格，reg 0；误译——serdiff 238 格逐字节等基线；误拒——bench 15 格 14 格输出等 bjq，ints-reduce 双 rc=5 为 b7/b9 共有既有上限，非 buf9 引入。
- 语料卫生：探针期望均来自 bjq/基线实测，未抄当前行为入基线。
- harness 入仓：seg3-buf9-serdiff.py、seg3-buf9-decode-probes.py、seg3-buf9-phase.py、seg3-buf9-bench.py、op-probes-buf9.py 随本 checkpoint 入 demos/bjq，可第三方复跑。
- claim 面清单：esc 回升主张由 phase 三窗 + bench 双口径探针覆盖；无回归主张由 serdiff/decode/op249 覆盖。

## 读数（min-of-9，b9/b7）

phase 三窗（关键格）：

| 格 | w1 | w2 | w3 | 判读 |
|---|---|---|---|---|
| esc-empty(parse) | 0.836 | 0.860 | 0.814 | 三窗一致胜，buf8 不可靠已修 |
| esc-tostring-len | 0.955 | 0.960 | 0.943 | 三窗一致胜 |
| strs-empty(parse) | 0.987 | 1.014 | 1.069 | 近中性 |
| strs-tostring-len | 0.957 | 1.002 | 1.024 | 近中性 |
| keys-empty(parse) | 1.035 | 1.035 | 0.927 | 混合，约 1.0 |
| keys-tostring-len | 1.018 | 1.125 | 0.822 | 窗间噪声大（load 7.9-10.6），中位 1.018 |
| objs-empty(parse) | 0.932 | 0.847 | 0.953 | 胜 |
| objs-tostring-len | 0.912 | 1.063 | 1.004 | 约 1.0 |
| ints-empty(parse) | 0.991 | 0.990 | 1.045 | 约 1.0 |
| ints-tostring-len | 1.004 | 1.221 | 0.961 | 噪声，约 1.0 |

bench 15 格（b9/b7）：strs 1.063、esc 0.897、keys 1.015、long 0.976、objs 1.007、deep 0.967、ints-ts 0.952、floats 1.067、ints-id 0.945、ints-empty 1.041、map-add 1.056、select 0.983、objs-map 0.778、keys-map 1.017、reduce 1.023（DIFF 为既有上限）。胜 8 格、负 7 格，中位约 1.007；esc 格 bench 口径 0.897 与 phase 三窗互证。测量窗 load 7.9-10.6，单格 ±0.06 噪声已如实注明，不据单格主张。

## 采用判定

采用 buf9 为日期段基线：esc 双格三窗一致胜（buf8 的核心缺陷已修）、正确性门全清、无格出现三窗一致的回归。残差：keys-tostring 窗间漂移未定性（疑 load 噪声，低载复测可定），strs-tostring bench 单格 1.063 与 phase 约 0.99 不一致，同归噪声待低载复测；两项均不阻塞日期段，报 muse 裁口径。

证据：/media/vdb/xiaohuoji-work/sajq-buf9-proto-53354/{phase.log,bench.log,serdiff.log,decode-probes.log,op-buf9.log}；本文件入仓 demos/bjq/RESULT-SAJQ-SEG3-BUF9-53354.md。
