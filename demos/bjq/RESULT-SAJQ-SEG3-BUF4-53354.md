# sajq 第三段性能备料八：ser_escaped 整段写出与 ser_value 直读（buf4 原型）

日期：2026-12-15（25027）
状态：备料原型完成，待 muse 裁定日期段或性能段开段；未推 main、未推分支（入仓推送待 53391）。

## 改动（seg3-buf4-transform.py，基线 buf3 sajq.sla，checkpoint 9e6cad5）

备料七后序列化相位差距约 7.6x（对 llvm），剩余在 ser_value 结构行走与 ser_escaped 逐字节 strs_byte。本轮：

- ser_escaped 改整段写出：plain 段（字节 >=32 且非引号、反斜杠、127）整段扫描后一次 ser_span_clamped memcpy 写 strs，替代逐字节 strs_byte。源跨度在 strs 内 strs_len 之下、目的为追加点，memcpy 不重叠。cap 语义逐项复刻逐字节 strs_byte：写得下的前缀照写，越过容量 134217728 的字节丢弃并置 err 5。
- 转义序列（2 字节与 6 字节 unicode 形）与 ser_value 字面量 null/false/true 改 ser_lit2/4/5/6：一次槽读/写加钳制写入；序列恰好填满至容量时全写且不置 err，与逐字节行为一致。
- ser_value 字段改 ld64 直读（nodes 指针外提），childs/pairs 区域指针外提至循环外，取消逐元素 node_get 与 region 调用。

原型树：/media/vdb/xiaohuoji-work/sajq-buf4-proto-53354（sajq-asm-buf4、sajq-llvm-buf4；sa 工具链 /media/vdb/xiaohuoji-work/sci-peep50607/zig-out/bin/sa，双后端构建 rc=0）。

## 正确性门（seg3-buf4-serdiff.py，238 格）

- buf4-asm 对 buf3-asm 逐字节全等 238/238（回归门）；buf4-llvm 对 buf4-asm 全等 238/238（后端门）。
- 对 bjq 真值：233/238 全等；5 格差异均为 buf4 与 buf3 一致的既有 cap 口径（2097153 位巨数格与 strs 累积 cap 格），非本轮引入，属待裁巨数截断口径。
- 格面覆盖改动面：全部转义类、控制字节 0x00-0x1f 与 0x7f、长 plain 段、转义密集串、unicode（含 astral）、需转义的键、空与嵌套结构、数组/对象内字面量、备料七数字格、strs 累积 cap 格（80 个 200 万位字符串 tostring）。
- op 探针 249 格双后端对 bjq：bjq_fails=0（jq_fails=22 为既有分歧格）。

## 计时（seg3-buf4-bench.py，先过 rc+stdout 哈希对 bjq 门，min-of-9，25027）

| 格 | bjq | llvm | buf3 | buf4 | buf4/buf3 | buf4/llvm |
|---|---|---|---|---|---|---|
| strs-tostring-len | 0.4854 | 0.5137 | 3.7879 | 2.4828 | 0.655 | 4.83 |
| esc-tostring-len | 1.4003 | 0.5960 | 4.1138 | 4.0941 | 0.995 | 6.87 |
| keys-tostring-len | 1.2036 | 0.6948 | 5.7147 | 4.8027 | 0.840 | 6.91 |
| long-tostring-len | 0.4828 | 0.9044 | 5.8151 | 3.5097 | 0.604 | 3.88 |
| objs-tostring-len | 0.9946 | 0.2781 | 2.4044 | 2.3100 | 0.961 | 8.31 |
| deep-tostring-len | 2.3974 | 0.3824 | 3.0242 | 2.7021 | 0.893 | 7.07 |
| ints-tostring-len | 0.2132 | 0.1906 | 1.5878 | 1.3980 | 0.880 | 7.33 |
| floats-tostring-len | 0.3021 | 0.2966 | 1.8887 | 1.8112 | 0.959 | 6.11 |
| ints-id-compact（对照） | 0.0972 | 0.2039 | 1.4001 | 1.4004 | 1.000 | 6.87 |
| ints-empty（对照） | 0.1775 | 0.0853 | 0.6828 | 0.7181 | 1.052 | 8.41 |

读数：字符串密集格收益 16-40%（long 0.604、strs 0.655、keys 0.840）；esc 格 0.995 持平——转义密集时 plain 段长为 1，整段写出无从发力，lit2 的节省被扫描与调用开销吃掉，如实记。数字格 ints 0.880 的收益来自 ser_value 直读（数字路径本身未动）；objs 0.961、floats 0.959 小幅收益。对照格 id-compact 1.000 平价；empty 格 1.052 为纯解析格、buf4 未触解析路径，属负载漂移（同窗 load 约 1.6），不判回退。buf4/llvm 全格 3.88-8.41，序列化相位剩余差距主要转回解析相位（备料六第一杠杆）与求值访问器。

## 残差与待裁

- 巨数截断/NUL 口径待裁不变（5 格 serdiff 差异为此口径，buf4 与 buf3 逐字节一致）。
- esc 格持平：转义密集串的下一杠杆是 ser_escaped 内的字节分类表或整段预扫描计数，未做。
- 解析相位仍是总差距第一杠杆（备料六结论不变）；求值访问器内联为第三杠杆。
- 入仓推送待 53391；?//、safd E2BIG 待裁；EXPAND 暂停不变。

## 证据

- 原型与日志：/media/vdb/xiaohuoji-work/sajq-buf4-proto-53354（seg3-buf4-transform.py、seg3-buf4-serdiff.py、seg3-buf4-bench.py、serdiff.log、bench.log、op-buf4.log、build-asm.log、build-llvm.log）
- 本文件：/root/kit-relay-xiaohuoji/RESULT-SAJQ-SEG3-BUF4-53354.md
