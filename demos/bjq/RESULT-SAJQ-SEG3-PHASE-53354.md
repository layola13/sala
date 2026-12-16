# sajq 第三段性能备料六：剩余 buf2/llvm 差距相位切分（prep，待 muse 裁段）

机器 25027，2026-12-15 05:0x-05:2x CST。对象：备料五 buf2 原型（checkpoint 2fe9d4b，/media/vdb/xiaohuoji-work/sajq-buf2-proto-53354/sajq-asm-buf2）。
方法：seg3-phase-split.py，15 格三方 bjq（GT）/llvm/buf2，先过 rc+stdout sha256+len 一致门，再 min-of-9 计时。语料：ints 500k（3.58MB）、objs 220k、deep 120k（5.58MB），与备料五同源生成式。
首跑日志被误启的第二实例截断丢失（已 kill 第二实例），重跑读数见 phase-split2.log；结论只用重跑读数。

## 相位读数（秒，min-of-9）

| 格 | 相位 | bjq | llvm | buf2 | buf2/llvm |
|---|---|---|---|---|---|
| ints-empty | 解析+平凡求值 | 0.1916 | 0.0941 | 0.6124 | 6.51x |
| ints-length | 解析+length | 0.0244 | 0.0982 | 0.7268 | 7.40x |
| ints-id-pretty | 解析+打印pretty | 0.1942 | 0.2900 | 1.5812 | 5.45x |
| ints-id-compact | 解析+打印compact | 0.0921 | 0.2147 | 1.4028 | 6.54x |
| ints-tostring-len | 解析+序列化+len | 0.2179 | 0.1808 | 1.8182 | 10.06x |
| ints-map-empty | 解析+迭代求值 | 0.1923 | 0.0987 | 1.0016 | 10.15x |
| ints-map-id | 解析+迭代+打印 | 0.2050 | 0.1798 | 1.8982 | 10.56x |
| objs-empty | 解析+平凡求值 | 0.8089 | 0.0941 | 1.4096 | 14.97x |
| objs-id-pretty | 解析+打印pretty | 0.3100 | 0.3965 | 2.5123 | 6.34x |
| objs-id-compact | 解析+打印compact | 0.1911 | 0.2883 | 2.3867 | 8.28x |
| objs-keys-len | 解析+keys求值 | 1.1851 | 0.3103 | 3.0957 | 9.98x |
| deep-empty | 解析+平凡求值 | 2.1007 | 0.1884 | 1.8019 | 9.57x |
| deep-id-pretty | 解析+打印pretty | 0.4944 | 0.6851 | 3.2888 | 4.80x |
| deep-id-compact | 解析+打印compact | 0.2030 | 0.4065 | 2.9084 | 7.15x |
| deep-recurse-num | 解析+递归求值+打印 | 10.5010 | 0.9111 | 9.1083 | 10.00x |
| deep-recurse-len | 解析+递归+收集+len | 10.4045 | 0.7966 | 8.9180 | 11.19x |

## 派生相位成本（以 empty 格为解析代理，id-empty 为打印增量）

- ints：buf2 解析约 0.6124、打印pretty增量 0.9688；llvm 解析 0.0941、打印增量 0.1959。差距：解析 6.51x、打印 4.95x。
- objs：buf2 解析约 1.4096、打印增量 1.1027；llvm 解析 0.0941、打印增量 0.3024。差距：解析 14.97x、打印 3.65x。
- deep：buf2 解析约 1.8019、打印增量 1.4869；llvm 解析 0.1884、打印增量 0.4967。差距：解析 9.57x、打印 2.99x。
- ints 迭代求值增量（map-empty 减 empty）：buf2 0.3892，llvm 约 0.0046（噪声内），迭代求值是独立杠杆。
- ints 序列化增量（tostring-len 减 empty）：buf2 1.2058，llvm 0.0866，序列化差距约 13.9x，为单格最大相位差距（ser_number 同型 scratch 收集未改与此一致）。

## print_value 静态普查（buf2 sajq.sla 第 9694-9836 行，143 行）

node_get 12 处、ld64 4、st_get 4、st_set 1、pairs_buf 3、strs_buf 2、childs_buf 1、out_byte 31、out_bytes 2、print_number 1、递归 print_value 3。打印增量差距 3-5x 与每节点 node_get/ld64 调用链形态一致；out_byte 31 处为结构字节（括号逗号冒号换行）逐字节调用，备料五槽内联后单次成本已降，整段结构写出为次级杠杆。

## 假格更正（差分门盲区，如实记录）

首版 deep-recurse 格用过滤器 ..|numbers：bjq 与 sajq 双后端均 rc=3 编译错误（numbers 非内建名），三方 rc+空 stdout 一致使一致门真空通过，读数 0.0017s 为假格。已抓出并以 ..|select(type=="number") 与 [..|select(type=="number")]|length 重测（上表末两行，rc=0、输出长 240000/7、三方哈希一致）。harness 已加 rc 非零即标 INVALID 的守卫。静默接受反例一例，属 harness 缺陷非 sajq 缺陷。

## GT 形态注记（不影响 buf2/llvm 口径）

bjq 的 empty 格慢于其 identity 格（objs 0.8089 对 0.3100、deep 2.1007 对 0.4944），bjq 对 empty 不走流式短路；llvm 的 ints-empty 与 objs-empty 同为 0.0941（min-of-9 四位小数巧合，未断言）。相位派生只用 buf2 与 llvm 两方，bjq 仅作正确性真值。

## 结论与杠杆排序三版

1. 解析相位是剩余差距第一杠杆：三语料解析差距 6.5-15.0x，且解析占 buf2 总时 39-56%。解析路径每值构造的 asm 叶访问器调用（备料三 st_get/in_byte/in_ptr 约 40%）在解析侧同型存在，源码级内联二轮应先覆盖解析热函数。
2. 序列化相位单格差距最大（13.9x）：ser_number 取消 scratch 收集（备料五 print_number 同法）加 ser 路径槽访问内联，预计直接回收 tostring/插值格。
3. 求值迭代与递归：map 迭代增量 buf2 0.3892 对 llvm 约 0；递归格 10-11x。求值路径访问器内联为第三杠杆。
4. 打印相位差距 3-5x 居末：print_value 的 node_get 链与结构字节整段写出，排在解析与序列化之后。

待裁不变：日期段开段或性能段先行；巨数容量截断语义与 NUL 指数位修复口径；入仓推送待 53391；?// 与 safd E2BIG 待裁；EXPAND 暂停。本轮无新待裁项。
