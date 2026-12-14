# sajq 第三段性能备料十：buf6 选择性内联（ser_ 回退）负结果 + 相位定位（53354）

日期：2026-12-15（25027）。基线 buf5（checkpoint 8a7d074）。原型树 /media/vdb/xiaohuoji-work/sajq-buf6-proto-53354（sajq-asm-buf6、sajq-llvm-buf6；sa 工具链 sci-peep50607，双后端构建 rc=0）。

## 改动

buf5 判定留了候选 (1)：只保留 eval/parse 热函数内联、回退 ser_value 邻域内联以回收 ser 格膨胀。buf6 从 buf4 源码出发，ser_ 前缀函数内 10 处访问器调用点保留调用形态，其余 642 处保持 buf5 文本内联，f_skip_ws/f_peek 直读保留。ser_ 内点分布：ser_value 1、ser_number 2、ser_span_clamped/ser_lit2/4/5/6/ser_span_digits/ser_zeros 各 1，ser_escaped/ser_digit_at/ser_i64_digits 为 0。

## 正确性门

- serdiff 238 格：reg_fails=0（对 buf5 逐格一致），par_fails=0，gt_fails=0，gt_known_cap=5（既有 cap 口径）。
- op249：bjq_fails=0（jq_fails=22 既有口径差）。
- bench 15 格输出与 bjq 等，除 ints-reduce 500k 双 rc=5（buf4/buf5/buf6 同，既有上限）。

## 计时（min-of-9，同窗，buf6/buf5）

| 格 | b6/b5 | b6/b4 |
|---|---|---|
| strs-tostring-len | 1.007 | 1.043 |
| esc-tostring-len | 1.025 | 1.006 |
| keys-tostring-len | 0.999 | 1.017 |
| long-tostring-len | 1.012 | 1.038 |
| objs-tostring-len | 1.091 | 0.992 |
| deep-tostring-len | 1.003 | 1.005 |
| ints-tostring-len | 1.088 | 0.950 |
| floats-tostring-len | 1.004 | 1.005 |
| ints-id-compact | 0.988 | 0.925 |
| ints-empty | 0.977 | 0.948 |
| ints-map-add | 1.037 | 0.940 |
| ints-select-sum | 1.043 | 0.923 |
| objs-map-ab | 1.034 | 0.905 |
| keys-map-alpha | 1.026 | 1.079 |
| ints-reduce（双 err） | 0.956 | 0.889 |

## 相位定位（seg3-buf6-phase.py，empty=纯解析 vs tostring|length）

| 格 | b5/b4 | b6/b5 |
|---|---|---|
| strs-empty（解析） | 1.011 | 1.002 |
| strs-tostring-len | 1.051 | 0.994 |
| keys-empty（解析） | 1.111 | 1.027 |
| keys-tostring-len | 1.004 | 1.037 |
| objs-empty（解析） | 0.941 | 1.053 |
| objs-tostring-len | 1.036 | 1.006 |
| ints-empty（解析） | 0.965 | 1.049 |
| ints-tostring-len | 0.933 | 1.018 |

注：跨窗读数波动明显（如 objs-tostring b5/b4 本窗 1.036、bench 窗 0.909），同窗 b6/b5 为准。

## 判定

假设证伪，buf6 不采用，buf5 仍为最优：

1. ser_ 内联是真收益不是膨胀源。回退后 objs/ints 序列化格慢 9%，求值格亦慢 3-4%（ser_value 的 node_get 内联在 tostring 路径上是热的）。b6/b5 中位约 1.025，仅 ints-empty/id-compact/reduce 三格略快。
2. buf5 的残差定位清楚了：keys 膨胀在解析相位（纯解析 b5/b4=1.111，对象解析路径），strs 残差在序列化相位（解析 1.011、总 1.051）但与 ser_ 内联点无关（b6/b5=0.994），objs/ints 解析受益（0.941/0.965）。
3. 与 bjq 的绝对差距仍以解析相位最大：strs 纯解析 buf5 1.397s vs bjq 0.301s，keys 纯解析 3.112s vs 0.902s。decode_run 逐字节 strs_byte 是解析相位主成本。

下一步：buf7 = buf5 + decode_run 普通字节整段化（plain run 扫描 + strs_span 批量追加，cap 边界按逐字节语义钳制：追加 cap 内前缀并置 err 槽 34=5），目标 strs/keys 解析相位。

待裁不变：日期段或性能段、巨数截断/NUL 口径、入仓推送待 53391、safd E2BIG、EXPAND 暂停。
