# esa 每候选SLA处理与mmap输出定价（muse 58143）
同窗单跑 user 时间：sagrep -c 241ms、normal 203ms、rg normal 65ms。
扫描本体已 SIMD 单遍；残差构成：每候选 SLA 侧循环/行界/拷贝 +
mmap 缺页 sys。下一步实现方向：runtime 全扫描 extern
（pattern+行计数+NUL 一次完成，normal 模式 extern 直接 writev 输出），
绕开每候选 SLA 处理。清盘回收约 1.1G，vdb 余 25G。
