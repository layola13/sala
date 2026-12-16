# sajq 第三段性能备料九：buf5 访问器内联（53354）

日期：2026-12-15（25027）。基线 buf4（checkpoint 87c4974）。原型树 /media/vdb/xiaohuoji-work/sajq-buf5-proto-53354（sajq-asm-buf5、sajq-llvm-buf5；sa 工具链 /media/vdb/xiaohuoji-work/sci-peep50607/zig-out/bin/sa，双后端构建 rc=0）。

## 改动（seg3-buf5-transform.py，基 buf4 sajq.sla）

asm 后端不做内联，st_get/node_get/ast_get 每次调用付全额调用开销。文本内联 let 形调用点（参数为简单变量/字面量）：

- st_get(st, N) 354 处 → 直读 LOAD64_AT(X, OFFSET_PTR(st, N * 8))
- node_get(st, I, F) 234 处 → 直读 nodes 基址 4096 的 (I * 4 + F) 槽
- ast_get(st, I, F) 64 处 → 直读 asts 基址 301989888 的 (I * 4 + F) 槽
- 嵌套参数点（索引内含调用）保留原样。
- f_skip_ws/f_peek 改直读槽位 22/23 与 ftext 字节，ws 判定内联，不再逐字节调 f_byte/is_ws/st_get。

语义不变：同槽位、同顺序、同返回值。

## 正确性门

- serdiff 238 格：reg_fails=0，par_fails=0，gt_fails=0，gt_known_cap=5（既有 cap 口径）。buf5 对 buf4 逐格一致，双后端一致。
- op249：bjq_fails=0（jq_fails=22 为既有口径差）。
- evalbench 8 格输出与 bjq 等（sha 前缀一致、rc=0），除 ints-reduce：buf4 与 buf5 在 500000 元 reduce 求和上同报 runtime error（bjq 输出 61977750000），5000 元同算式三方一致 619777500，为既有上限行为，非本轮回归。

## 计时（min-of-9，同窗，buf5/buf4）

求值格（seg3-buf5-evalbench.py）：

| 格 | buf5/buf4 | buf5/bjq |
|---|---|---|
| ints-map-add | 0.915 | 7.90 |
| ints-select-sum | 0.896 | 8.44 |
| objs-map-ab | 0.906 | 2.81 |
| keys-map-alpha | 0.973 | 17.42 |
| ints-reduce（双 err） | 0.968 | 1.66 |
| ints-empty | 0.996 | 3.58 |
| ints-id-compact | 0.938 | 14.99 |
| objs-tostring-len | 0.994 | 2.52 |

序列化格（seg3-buf5-bench.py，gate 全 PASS）：

| 格 | buf5/buf4 | buf5/llvm |
|---|---|---|
| strs-tostring-len | 1.049 | 5.27 |
| esc-tostring-len | 0.977 | 6.98 |
| keys-tostring-len | 1.042 | 6.11 |
| long-tostring-len | 0.997 | 4.28 |
| objs-tostring-len | 1.099 | 7.71 |
| deep-tostring-len | 0.968 | 7.20 |
| ints-tostring-len | 0.940 | 6.50 |
| floats-tostring-len | 0.970 | 6.22 |
| ints-id-compact | 0.940 | 6.41 |
| ints-empty | 0.981 | 8.04 |

## 判定

混合结果，如实报：访问器密度高的求值与数值路径受益（0.896–0.973，ints 格 0.940），纯序列化字符串格无收益且有 4–10% 代码膨胀代价（strs 1.049、keys 1.042、objs 1.099）。全格中位约 0.97。内联对求值相位是真杠杆但幅度有限；与 bjq 的主差距仍在求值结构（keys-map-alpha 17.42x）与解析/打印相位，不在本杠杆覆盖内。

下一步候选：(1) 只保留 eval/parse 热函数的内联、回退 ser_value 邻域内联以回收 ser 格膨胀；(2) decode_string 内层（逐字节 strs 追加）整段化，与 buf4 的 ser_span 同法；(3) 数字解析快路径。

待裁不变：日期段或性能段、巨数截断/NUL 口径、入仓推送待 53391、safd E2BIG、EXPAND 暂停。
