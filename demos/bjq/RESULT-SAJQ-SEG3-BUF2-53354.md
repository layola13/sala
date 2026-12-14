# sajq 第三段性能备料五：槽访问内联 + 数字跨度直写原型（prep，待 muse 裁段）

机器 25027，2026-12-15 04:2x-04:5x CST。基线：备料四缓冲原型（checkpoint 14107d5，sajq-asm-buf）。
原型树：/media/vdb/xiaohuoji-work/sajq-buf2-proto-53354（sajq-asm-buf2，未覆盖备料四产物）。
变换：seg3-buf2-transform.py（基备料四 sajq.sla）；计时：seg3-buf2-bench.py（min-of-7，五方 bjq/llvm/inline/buf/buf2）；数字差分：seg3-buf2-numdiff.py；op 探针：op-probes-buf2.py。
构建：sa 工具链 /media/vdb/xiaohuoji-work/sci-peep50607/zig-out/bin/sa，构建前 free available 12G。

## 做法

(a) 槽访问内联：out_byte/out_bytes/out_flush 的槽 14（strs_len）、槽 93（缓冲长）、槽 37（out_file）访问全部改原始 LOAD64_AT/STORE64_AT 形（同 strs_byte 写法），消除每字节三次 st_get/st_set 调用。新增 out_fill：零段与缩进空格按缓冲块填充，槽 93 每块只读写一次；out_zeros/out_indent 改走 out_fill。
(b) print_number 取消 scratch 收集：整数段与小数段留在 token 跨度内，total 与前导零 lead 用偏移算术计算，数字段经 out_span_digits 整段写出（至多两段 out_bytes，在整数/小数边界切分），第一位数字经 num_digit_at 按偏移取。旧 scratch 容量语义逐项复刻：数字总长超过 scratch 容量 2097152 时 total 截断为 2097152-mark 并置 err 槽 34 为 5，与旧 scratch_push 满仓行为一致。print_i64_digits 改除数步进（无 scratch，负数仍不输出，与旧行为一致）。
未改：ser_number（tostring/插值序列化路径）有同型 scratch 收集段，本轮不动，记为残差；num_fmt 计算数路径（src==4）与 src==3 直写路径不动。

## 正确性（差分门控计时）

- 有效格 22/22：rc+stdout sha256+len 与 bjq 真值一致（valid mismatch 0，五方同格全等）。
- 错误格 9/9：与 inline 基线逐字节相同（rc+stdout+stderr 归一化），含错误值 stderr 路径三格、输出后错误、raw0 NUL 中止。
- CLI 格 2/2：help/version 与 inline 逐字节相同。
- op 探针 249 格：bjq_fails=0（buf2+llvm 双后端）。
- 数字差分 136 格（seg3-buf2-numdiff.py，buf2 对 buf 与 bjq 双比）：130 格全等；6 格分歧分两类如实记录：
  - 4 格 buf2==buf≠bjq：2097153 位与 2100000 位全 1 巨数（裸值与数组各一），sajq 既有 scratch 容量截断（输出 2097152 位），buf2 按设计复刻，非本轮引入。
  - 2 格 buf2≠buf：0. 后 100 个零加 2100000 个 1 的巨数，旧 buf（含 inline 与 llvm 基线，已实测同病）在 scratch 满仓时 print_i64_digits 的 scratch_push 全部失败、读出界外零字节，指数位输出为 NUL 字节；buf2 输出正确指数位 3050（截断语义下的 adj 值，与 buf 的 E- 位置与总长一致）。即 buf2 顺带修复一处既有 NUL 污染 bug；截断精度与 bjq 的分歧仍在，口径待 muse 裁。

## 计时读数（五方 min-of-7；buf/buf2 与 inline/buf2 大于 1 为 buf2 更快）

| 格 | inline | buf | buf2 | buf/buf2 | inline/buf2 | buf2/llvm | 备料四 inline/buf |
|---|---|---|---|---|---|---|---|
| ints-500k-id | 1.9920 | 1.9038 | 1.6025 | 1.19x | 1.24x | 8.08x | 1.00x |
| ints-500k-id-compact | 1.7976 | 1.7227 | 1.3989 | 1.23x | 1.29x | 6.68x | 1.05x |
| floats-450k-id | 2.7948 | 2.6883 | 1.8967 | 1.42x | 1.47x | 4.87x | 1.09x |
| deep-120k-id | 4.2054 | 4.5076 | 3.3887 | 1.33x | 1.24x | 5.53x | 0.91x |
| flat-objects-220k-id | 2.9903 | 3.1156 | 2.7032 | 1.15x | 1.11x | 7.12x | 0.90x |
| flat-objects-220k-sortkeys | 2.6887 | 2.7952 | 2.5942 | 1.08x | 1.04x | 8.71x | 0.93x |
| strings-300k-raw | 1.0067 | 1.1952 | 1.1166 | 1.07x | 0.90x | 12.38x | 0.85x |
| mapfield-20k | 0.1826 | 0.1793 | 0.1265 | 1.42x | 1.44x | 12.72x | 1.02x |
| mapfield-20k-unbuf | 0.2946 | 0.1911 | 0.2781 | 0.69x | 1.06x | 3.29x | 0.90x |
| one-long-string-9M-id | 2.8039 | 1.4938 | 1.4055 | 1.06x | 1.99x | 3.38x | 2.17x |
| strings-300k-id-compact | 1.6945 | 1.2053 | 1.1217 | 1.07x | 1.51x | 6.09x | 1.44x |
| strings-300k-id | 1.7954 | 1.2064 | 1.1973 | 1.01x | 1.50x | 5.57x | 1.25x |
| esc-strings-id | 0.9080 | 0.9026 | 0.7991 | 1.13x | 1.14x | 7.74x | 0.99x |
| nulls-700k-id | 1.5039 | 1.3074 | 1.1937 | 1.10x | 1.26x | 10.93x | 1.17x |
| giant-number-id | 0.0162 | 0.0138 | 0.0071 | 1.94x | 2.27x | 1.45x | 1.21x |
| giant-number-exp | 0.0019 | 0.0025 | 0.0015 | 1.63x | 1.29x | 0.88x | 0.85x |
| ints-500k-len | 0.7041 | 0.7099 | 0.7274 | 0.98x | 0.97x | 7.81x | 1.02x |
| ints-500k-empty | 0.7952 | 0.6882 | 0.7154 | 0.96x | 1.11x | 6.88x | 0.98x |
| numbers-id | 0.0019 | 0.0018 | 0.0018 | 0.98x | 1.04x | 1.49x | 1.23x |
| unicode-id | 0.0016 | 0.0016 | 0.0017 | 0.93x | 0.96x | 0.99x | 1.06x |
| dup-keys-id | 0.0013 | 0.0012 | 0.0011 | 1.05x | 1.16x | 0.79x | 1.03x |
| raw0-strings | 0.0016 | 0.0016 | 0.0015 | 1.03x | 1.03x | 1.13x | 0.90x |

定点复测（min-of-15，负载约 1.1 的较静窗口，四方 inline/buf/buf2/llvm）：ints-500k-id buf/buf2=1.28x、inline/buf2=1.28x；deep-120k-id 1.30x/1.14x；strings-300k-raw 0.98x/1.00x（主窗口 0.90x 为负载噪声，复测回到平价）；mapfield-20k-unbuf 0.89x/0.97x（小绝对值格，跨窗口读数不稳，buf2 与 inline 在噪声内）。

## 结论（分裂读数，不平滑）

1. (b) 兑现：ints-id 从备料四 1.00x 升到 inline/buf2 1.24-1.28x，floats 1.42x（buf/buf2）、giant-number 1.94x；print_number 每位 scratch_push 成本已消除，数字段整段 memcpy。
2. (a) 兑现：备料四结构字节格回退全部回收——deep 0.91x→1.24x（复测 1.14x）、flat-objects-id 0.90x→1.11x、sortkeys 0.93x→1.04x、esc 0.99x→1.14x；strings-raw 0.85x→复测平价 1.00x（raw 路径每输出一次 flush+fwrite，缓冲多一次拷贝，结构性残差约在噪声边界）。
3. 长串与 compact 字符串收益保持：one-long-string inline/buf2=1.99x（buf/buf2=1.06x，跨窗口绝对值有噪声）、strings-compact 1.51x。
4. 残差：buf2/llvm 仍 3.4-12.7x（打印重格），下一杠杆不在输出缓冲——print_value 每节点 node_get/ld64 调用链、每数一次 print_number 调用与 token 扫描、解析路径占比（ints-len/empty 两格 buf2 无收益，成本在解析与求值）；ser_number 同型 scratch 收集未改（tostring 路径）；scratch 容量截断与 NUL 修复口径待 muse 裁；mapfield-unbuf 小格读数不稳，未断言。

待裁不变：日期段开段或性能段先行；入仓推送待 53391；?// 与 safd E2BIG 待裁；EXPAND 暂停。本轮新增待裁：巨数容量截断语义（保留复刻还是改全精度）与 NUL 指数位修复的口径确认。
