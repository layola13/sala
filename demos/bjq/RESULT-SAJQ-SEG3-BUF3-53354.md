# sajq 第三段性能备料七：ser_number span 化（buf3 原型）

日期：2026-12-15（25027）
状态：备料原型完成，待 muse 裁定日期段或性能段开段；未推 main、未推分支（入仓推送待 53391）。

## 改动（seg3-buf3-transform.py，基线 buf2 sajq.sla，checkpoint 2fe9d4b）

备料六相位切分指出序列化相位单格差距最大（tostring 增量 buf2 1.2058s 对 llvm 0.0866s，约 13.9x），与 ser_number 仍走 scratch 收集一致。本轮把 buf2 对 print_number 的 span 化改法同型移植到序列化路径：

- ser_number 取消 scratch_push 收集：total/lead 由 token 跨度偏移算术得出；旧 scratch 容量语义逐项复刻（收集截断于容量 2097152、err 槽 34 置 5、total 上限 2097152-mark）。
- 数字发射改 ser_span_digits：至多两段 memcpy（整数段、 小数段）整段写 strs。cap 语义复刻逐字节 strs_byte：写得下的前缀照写，越过 strs 容量 134217728 的字节丢弃并置 err 5。源跨度恒在追加点之前（src==2 的 token 位于 strs 内 strs_len 之下），memcpy 不重叠。
- 零填充改 ser_zeros：一次槽读/写加钳制写入，替代逐字节 strs_byte 循环（实际可达零长受 adj>=-6 约束很小，此项为同型完整性）。
- ser_i64_digits 取消 scratch（除数行走，与 print_i64_digits 同形，负数仍不发射）。
- ser_digit_at 与 num_digit_at 同体复制一份，避免依赖前向引用（num_digit_at 定义在 ser_number 之后）。

原型树：/media/vdb/xiaohuoji-work/sajq-buf3-proto-53354（sajq-asm-buf3、sajq-llvm-buf3；sa 工具链 /media/vdb/xiaohuoji-work/sci-peep50607/zig-out/bin/sa，双后端构建 rc=0）。

## 正确性门（对 bjq 真值与 buf2 回归双门）

- serdiff 506 格（seg3-buf3-serdiff.py：65 个数字 token × 7 个 ser 过滤器 tostring/tojson/插值/@text/[tostring]/{v:tostring}/fromjson 往返，加 9 个结构格）：buf3 对 buf2 逐字节全等 506/506；buf3-llvm 对 buf3-asm 全等 506/506；对 bjq 484/506，22 格差异全部为 ≥2097152 位巨数 token 的既有 cap 残差（sajq rc=5 无输出、bjq 全量输出，buf3 与 buf2 在这些格逐字节一致，属待裁的巨数截断口径，非本轮引入）。
- strs 累积 cap 探针（seg3-buf3-capprobe.py：100 个 200 万位数字的数组 tostring，strs 写入约 200MB 越过 134217728 容量）：buf3 与 buf2 同为 rc=5、输出长 0，逐字节一致；bjq rc=0 输出 200000104 字节。cap 跨越行为与旧版一致。
- op 探针 249 格双后端对 bjq：bjq_fails=0（jq_fails=22 为 bjq/jq 既有分歧格）。
- numdiff 136 格（打印路径回归）：buf3 对 buf2 全等（buf_eq 全 True）；对 bjq 6 格差异均为既有 cap 截断（2097153 对 2097154 位等），与备料五口径一致。
- 假格自查：首版 cap 探针 1e150000000 因 adj>=prec 走科学计数法只输出 15 字节，未真正压到 strs 容量，已改累积型探针重测（上条）。

## 计时（seg3-buf3-bench.py，先过 rc+stdout 哈希对 bjq 门，min-of-9，25027）

| 格 | bjq | llvm | buf2 | buf3 | buf3/buf2 | buf3/llvm |
|---|---|---|---|---|---|---|
| ints-tostring-len | 0.2177 | 0.1953 | 1.8853 | 1.5201 | 0.806 | 7.78 |
| ints-tojson-len | 0.2997 | 0.1869 | 1.8942 | 1.5118 | 0.798 | 8.09 |
| floats-tostring-len | 0.3191 | 0.3123 | 2.7891 | 1.8921 | 0.678 | 6.06 |
| objs-tostring-len | 1.0264 | 0.2785 | 2.4849 | 2.4104 | 0.970 | 8.66 |
| deep-tostring-len | 2.3073 | 0.3088 | 2.8893 | 2.9910 | 1.035 | 9.68 |
| ints-map-tostring | 0.3930 | 0.2806 | 2.7982 | 2.4893 | 0.890 | 8.87 |
| ints-id-compact（对照） | 0.0929 | 0.1892 | 1.4080 | 1.3927 | 0.989 | 7.36 |
| ints-empty（对照） | 0.1949 | 0.0897 | 0.6988 | 0.7158 | 1.024 | 7.98 |

读数：数字密集的 ser 格收益 11–32%（floats 数字段最长收益最大 0.678）；objs 格数字短、结构与键名 strs_byte 占主导，收益仅 3%；deep 格 1.035 与对照格漂移带（0.989–1.024）同量级，不判回退。按 ints-empty 作解析地板折算 ser 增量：buf2 约 1.19s、buf3 约 0.80s、llvm 约 0.11s，ser 相位差距由约 13.9x 收窄到约 7.6x；剩余差距在 ser_value 结构行走（node_get 与结构字节 strs_byte）与解析相位（备料六第一杠杆，未动）。

## 残差与待裁

- 巨数截断/NUL 口径待裁不变（22 格 serdiff 差异与 6 格 numdiff 差异均为此口径，buf3 与 buf2 逐字节一致）。
- ser 剩余杠杆：ser_value 结构字节整段写出（类 print_value 第四杠杆）、字符串转义 ser 路径；解析相位仍是总差距第一杠杆（备料六结论不变）。
- 入仓推送待 53391；?//、safd E2BIG 待裁；EXPAND 暂停不变。

## 证据

- 原型与日志：/media/vdb/xiaohuoji-work/sajq-buf3-proto-53354（seg3-buf3-transform.py、seg3-buf3-serdiff.py、seg3-buf3-bench.py、seg3-buf3-capprobe.py、serdiff.log、bench.log、capprobe.log、op-buf3.log、numdiff-buf3.log）
- 本文件：/root/kit-relay-xiaohuoji/RESULT-SAJQ-SEG3-BUF3-53354.md
