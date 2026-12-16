# esa runtime 零拷贝（muse 57101）

移植 sci main 的 mmap 路到 sci-runtime（cb 基线）：BufferHandle.mapped
+ sa_fs_read_file 对 ≥64KiB regular file 走 MAP_PRIVATE mmap
（PROT_READ|WRITE COW，deinit munmap），其余原 smp 拷贝/回退不变。
注：libsa_std.a 按 sa 二进制相对路径 artifacts/sa_std/ 取，
须用 sci-runtime 自己的 sa 重链，cb sa 链的是 cb lib（strace 实证）。

验证：verify_esa 24/24；strace 见 mmap(NULL,100000000,...)。
AB 同窗中位（load~4.9，repeats 15）：
- low prev 197.2 → mmap 126.5ms（rg 32.4）
- low absent 140.4 → 63.4ms（rg 31.0）
- high 351.0 → 281.4ms（rg 95.9）
残差：两遍 SWAR 扫描为主；下一步 SSE2 PTR_SCAN（新 sci 已有）
或融合 NUL+首字节一遍。
