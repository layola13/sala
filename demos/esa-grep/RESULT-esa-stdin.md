# esa stdin suppress 流式（Muse 55222，2026-12-15）

## 定价（55217）与裁定
- stdin 不可回绕，两趟不可行；普通模式 late-NUL 语义与流式打印冲突，全缓冲/spool 不做，保留 materialized。只做 suppress 最小流式。

## 实现
- 新生产者 io:scan_stdin(Pat, Flags, Disp, Prefix)：sa_io_read 64KiB 窗口读 stdin 进复用 Vec-backed Bytes（131072 预填，carry 区+窗口）；整行扫描，未完行尾 carry 到窗首；超长行片 overlap 尾巴同 scan_file；binary 逐窗检测；返回 Packed=Count+Binary*2^40。
- sagrep stdin -c/-l 走 scan_stdin，普通模式保留 read_file(/dev/stdin) guarded。
- 顺带修 infer：file:scan_file/io:scan_stdin 的 Pat/Disp 参数派生 Bytes（此前 scan_normal 靠 trace 兜底，新调用链暴露 4011）；sagrep scan_normal 加 Flags+0 定型锚。
- 探针：stdin -c 计数、-l、70000 字节长行、late-NUL -c、late-NUL 普通模式 binary notice、空输入，均与预期一致（普通模式 GNU grep 打印行、sagrep 报 binary notice，为既有语义差，差分归一化覆盖）。
- 差分 24/24 fails=0。

## 八格同窗（repeats 15，load before 7.23/17.95/34.20，after 6.09/12.18/28.62）
中位 sagrep 倍数：low 1142.4/27.83x；high 1265.9/7.48x；high/-c 1029.8/13.13x；high/-i 1237.0/5.60x；sci src/-r 190.1/11.59x；5000 small/-r 780.2/29.63x；sci src/-l 192.8/16.68x；--files 116.5/16.38x。load 低位轮，绝对值历轮最快；未超越 rg。
