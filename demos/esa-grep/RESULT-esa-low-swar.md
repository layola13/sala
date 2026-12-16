# esa low 定价攻坚：SWAR 扫描（muse 57029）

定价（100MB low，125 命中，pipe sink，中位）：
- normal 980ms / -c 1003ms / absent-q 893ms / -c absent-q 782ms / rg 93ms
- 即每命中层≈0，固定层≈780-900ms/文件，与命中无关。
- perf：两个字节环热点 + clear_page/rep_movs；user 0.49s sys 0.33s。
- 根因：cb-seg94 的 PTR_SCAN_U8 是逐字节宏（SSE2 拦截在新 sci），
  且全文件扫两遍：NUL 二进制检测 + pattern 首字节候选扫描，各 100MB 字节环。

修复：`esa_swar_scan`（PTR_READ_UNALIGNED_U64 + hasbyte SWAR，命中词内
PTR_SCAN_U8 精确复核防假阳性，尾部字节扫），用于 NUL 检测与候选首字节扫描。
print.rs/expr_call.rs 发射 + helper.sla.txt 同步。SWAR 探针先验：byte3 命中位正确。

验证：verify_esa 24/24。
- lowprice：normal 980→700ms，absent-q 893→515ms，-c absent-q 782→503ms，rg 114ms。
- AB 交错：low prev 1102→new 789ms（rg 109）；high new 1606ms（rg 605，
  八格 prev2 high 1708ms），无回归。
- 残差固定层≈500ms：read_file 拷贝/页故障 + 两遍 SWAR；下一步是
  runtime 零拷贝/mmap 或新 sci SSE2 PTR_SCAN，esa 侧已近顶。
- 八格（SWAR 前，repeats 15）：low 9.55×/1026ms、high 2.88×、high-c 3.41×、
  high-i 4.85×、sci-r 4.40×、small 7.41×、-l 5.12×、--files 8.88×（rg 11.7ms 异常快）。
