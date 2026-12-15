# esa 普通模式两趟 scan_file（Muse 55189，2026-12-15）

## 定价（55180）与裁定
- 单趟真流式与 late-NUL 语义冲突（binary 可在文件尾出现，已 flush 行收不回）；全缓冲单趟逐字节回填抵消零拷贝。Muse 裁定两趟。

## 实现
- sagrep 普通模式：第一趟 scan_file 强制 -c 位（suppress）做 binary 检测+计数；binary 且有命中只报 Binary file notice；非 binary 第二趟 scan_file 原 flags 打印行。无命中不跑第二趟。stdin 仍 materialized guarded。
- 差分 24/24 fails=0（含 late-nul spec）；跨界探针 cross/crossbin 全过（binary notice 正确、stdout 空）。

## 八格同窗（repeats 15，load before 49.24/48.78/44.89，after 56.31/54.22/49.35）
中位 sagrep 倍数：low 3192.7/40.49x；high 4352.0/7.18x；high/-c 3641.5/15.81x；high/-i 4846.4/3.30x；sci src/-r 997.0/22.45x；5000 small/-r 3052.0/38.11x；sci src/-l 511.1/15.44x；--files 491.7/21.03x。load 为历轮最高，绝对值不可比；未超越 rg。普通格现为两趟窗口扫描，整文件逐字节 materialize 已全路径消除（stdin 除外）。
