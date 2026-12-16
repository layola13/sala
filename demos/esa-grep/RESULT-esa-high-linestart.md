# esa high 输出路：行首增量跟踪（muse 56778）

同窗复测（verify.py 口径语料，pipe sink，repeats 7+1 warmup，中位）：
- low：sagrep 906ms / rg 106ms / grep 80ms
- high：sagrep 16319ms / rg 701ms / grep 521ms（慢属实，非倍数伪影）

根因：`esa_scan_raw` 每命中向后找行首时无条件 PTR_COPY 4096B 到 chunk 再逐字节回扫；
high 625k 命中 = 2.56GB 拷贝 + 回扫，用户态 16s（sys 0.48s），与输出 write 无关
（obuf 已 16KiB 批量）。

修复（print.rs 发射 + helper.sla.txt 同步）：维护 `ls_cur` 行首游标，
命中后 ls_cur=le+1；下一命中 gap<=8192 时 PTR_SCAN_U8 前进跨行（总 O(n)），
gap>8192（low 稀疏）走原 4096B 回扫，避免逐行 scan 调用拖慢 low。

验证：verify_esa 24/24 fails=0。AB 同窗交错（repeats 7 中位，load 2.8→9.4）：
- low：prev 1291ms → new 1204ms（rg 120ms），无回归
- high：prev 17591ms → new 2101ms（rg 898ms），8.4× 提速；仍慢 rg 约 2.3×，未超越。
