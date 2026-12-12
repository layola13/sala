# sajq 实现与性能记录

## Blood bjq 目标探针（muse 50517，2026-12-12）

规格面盘点见 README.md。ground truth：bjq 0.1.1（官方 install-bjq.sh 安装，脚本 sha256 `b8074d44b6e073b1a9843f03360ff4fe484606dd31ba62174b68b03fab27f1ee`，二进制 sha256 `c279b1f2eb2fafff4c01835baa740ce9acfe88e539b4b8082105b6d6f5ad70a2`，glibc 2.39 满足 2.34+），jq-1.7 同盒对照。原型 sajq（SLA 约 1400 行 + C 平台垫片）双后端构建 RC=0。

### 正确性（差分对拍）

`verify.py` 共 71 格：58 格等值/错误格全部 PASS（asm 与 LLVM 两路一致），13 格探针格中 12 格与 bjq 逐字节对齐，1 格为已知缺口（赋值运算符 `select(.a = 1)`，bjq 支持、原型子集外）。期望输出每轮由 bjq 与 jq 现跑产生，不取自 sajq 自身行为；bjq 与 jq 分歧格以 bjq 为准（如前导零 `0123`：bjq 与 sajq 均拒绝，jq 接受）。

反例三类覆盖：

- 静默接受：前导零、尾逗号、字符串内裸控制字符、非法转义、过滤器尾随垃圾、未闭合构造、孤代理对 `\ud83d`（bjq/jq/sajq 三方均拒绝）。
- 误译：重复键后值胜出、跨类型比较（字符串 > 数字按 jq 序）、数字规范化（`1e2`→`1E+2`、`-12.5e2`→`-1.25E+3`、`1.50` 保留尾零、大整数逐位保留）、计算数排版（`length` 的 1250 / 0.1 / 1e+16 / 1e+21 边界全对齐）、嵌套构造多值展开。
- 误拒：100 层嵌套、转义与代理对、多值流、空对象/数组、对象迭代均正常通过；600 层嵌套三方一致拒绝（原型深度上限 512）。

首轮 59 格曾 12 FAIL，根因三处并已修复：临时结果表截断吞掉管道/构造的中间结果；对象构造冒号标志缺失导致值过滤器被简写形式覆写；嵌套对象构造的 astpairs 互相覆盖（曾段错误，改 scratch 收集后拷贝）。

### 性能（25027 同窗，load 11.95–17.94 高载）

语料：种子生成的 150k 记录 NDJSON 访问日志（14,300,427 字节）与 50k 元素数组（2,213,932 字节）。每格先验四方输出 sha256 一致，再取 5 次中位 wall ms。25027 当时多成员长跑进程占核，绝对读数受载污染，比值仅作同窗参考；低载复测待排。

| 场景 | sajq-asm | sajq-llvm | bjq | jq | llvm/bjq | asm/bjq |
|---|---:|---:|---:|---:|---:|---:|
| select+构造（bjq 官方 verify 格） | 17913.3 | 2298.9 | 880.8 | 6914.9 | 2.61 | 20.34 |
| 字段提取 `.user.id` | 19312.6 | 1413.4 | 876.5 | 5490.3 | 1.61 | 22.03 |
| select+路径 | 20598.8 | 2188.9 | 1501.9 | 8903.5 | 1.46 | 13.72 |
| 恒等 `-c` | 24604.1 | 3375.3 | 1479.2 | 9598.1 | 2.28 | 16.63 |
| 数组收集 `[.[] \| .name]` | 2811.8 | 401.0 | 302.2 | 2100.7 | 1.33 | 9.31 |
| 数组 `length` | 2885.5 | 217.7 | 114.9 | 1507.4 | 1.89 | 25.10 |

读数解读：LLVM 版 sajq 距 bjq 1.3–2.6 倍、快于 jq 约 3–7 倍——最小原型在算法面（流式逐值解析、arena 节点）没有数量级差距，差距主要在 bjq 的成熟优化。asm 版慢 LLVM 版约 7–13 倍，是后端代码质量差距而非算法差距。

### 后端发现：asm 窥孔优化误编译

同一 `sajq-prepared.sa`（cb-seg94-land 后端）：`--asm-opt=off` 构建 71/71 格全过；默认 `--asm-opt=roundtrip` 与 `--asm-opt=basic` 两档构建均在平凡输入上段错误（`echo '{"a":1}' | ./sajq-asm-rt -c .` → SIGSEGV）。sagrep 的 asm 构建同样固定 `--asm-opt=off`。复现材料：本目录 `sajq.sla` + `build.py`（把 `--asm-opt=off` 改为默认即复现）。

### 复现

```sh
python3 build.py asm && python3 build.py llvm
python3 verify.py && python3 verify.py --llvm
python3 bench.py
```

原始日志在 25027 `/media/vdb/xiaohuoji-work/bjq-50517/sajq/`（verify-asm4.log、verify-llvm4.log、bench.log、opt2-bench.log）。
