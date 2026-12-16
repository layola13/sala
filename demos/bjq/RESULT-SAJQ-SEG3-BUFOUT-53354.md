# sajq 第三段性能备料四：打印整段缓冲原型（prep，待 muse 裁段）

机器 25027，2026-12-15 04:0x CST。基线：访问器内联原型（checkpoint c78dc11）。
原型树：/media/vdb/xiaohuoji-work/sajq-buf-proto-53354（sajq-asm-buf）。
变换：seg3-buf-transform.py（基 sajq-inline.sla）；计时：seg3-buf-bench.py（min-of-7，四方 bjq/llvm/inline/buf）。

## 做法

- out_byte/out_bytes 改为写入 8MiB 输出缓冲（strs 区尾部偏移 125829120 隔离，槽 93 记长，init 清零 0..127 槽）；strs_len >= 125824768 时回退 fputc/fwrite 直写，保证 num_fmt 在 strs_len 处的 64 字节暂写不碰缓冲。
- out_flush 写当前 out_file。冲刷点：print_result2 全部出口、stderr 错误值切换前与打印后、nulerr 路径、help/version 出口、sajq_run 终局 fflush 前。--unbuffered 语义保留（每输出冲刷到 FILE 后原有 fflush 照常）。
- print_escaped：平文段整段 out_bytes（memcpy），转义字节保留原分支链。
- print_number：数字段与零段经 out_digits/out_zeros 整段存入缓冲（一段一次调用）；null 字面量去掉 scratch 绕行。

## 正确性（差分门控计时）

- 有效格 22/22：rc+stdout sha256+len 与 bjq 真值一致（valid mismatch 0）。含 9MB 单字符串（冲刷边界）、20 万位巨数、sort-keys、raw0、unbuffered、深嵌套 pretty、转义串。
- 错误格 9/9：与 inline 基线逐字节相同（rc+stdout+stderr 归一化），含错误值 stderr 路径三格、输出后错误、raw0 NUL 中止。
- CLI 格 2/2：help/version 与 inline 逐字节相同。
- op 探针 249 格：bjq_fails=0（buf+llvm 双后端）。

## 计时读数（inline/buf，>1 为 buf 更快）

| 格 | inline | buf | inline/buf | buf/llvm |
|---|---|---|---|---|
| one-long-string-9M-id | 2.8011 | 1.2914 | 2.17x | 3.28x |
| strings-300k-id-compact | 1.5912 | 1.1020 | 1.44x | 5.53x |
| strings-300k-id | 1.6260 | 1.3044 | 1.25x | 6.61x |
| giant-number-id | 0.0177 | 0.0146 | 1.21x | 2.92x |
| nulls-700k-id | 1.4140 | 1.2086 | 1.17x | 12.00x |
| floats-450k-id | 2.8247 | 2.5904 | 1.09x | 8.42x |
| ints-500k-id-compact | 1.8961 | 1.8005 | 1.05x | 8.42x |
| ints-500k-id | 1.9168 | 1.9100 | 1.00x | 9.64x |
| ints-500k-len | 0.7117 | 0.6989 | 1.02x | 6.98x |
| esc-strings-id | 0.9018 | 0.9077 | 0.99x | 10.30x |
| flat-objects-220k-sortkeys | 2.5831 | 2.7855 | 0.93x | 12.70x |
| deep-120k-id | 3.9992 | 4.4139 | 0.91x | 7.27x |
| flat-objects-220k-id | 2.7897 | 3.0986 | 0.90x | 7.81x |
| mapfield-20k-unbuf | 0.1993 | 0.2221 | 0.90x | 2.90x |
| strings-300k-raw | 1.0172 | 1.1943 | 0.85x | 9.80x |

## 结论（分裂读数，不平滑）

1. 缓冲整段写出只在长平文段主导的格上兑现（长串 2.17x、compact 字符串 1.44x）；ints-id 1.00x 说明打印成本不在 fputc，而在 print_number 收集段每位 scratch_push 调用（500k 数 x 约 7 位）加每数一次 print_number 调用。
2. 结构字节密集格（对象/深嵌套 pretty、raw 多输出）回退 7-15%：新 out_byte 每字节三次槽访问（st_get 14、st_get 93、st_set 93，均未内联的调用）贵于一次 fputc 调用。
3. 备料五方向（杠杆一第三步）：(a) out_byte 槽访问改原始 LOAD64/STORE64 内联形（同 strs_byte 写法）；(b) print_number 收集段取消 scratch_push：整数段与小数段在输入中本就连续，前导零用偏移算术剥离，数字段直接从输入跨度整段写出。两项预期同时回收结构格回退与 ints-id 打印成本。

待裁不变：日期段开段或性能段先行；入仓推送待 53391；?// 与 safd E2BIG 待裁；EXPAND 暂停。
