# esa SIMD scan extern（muse 57500）
PTR_SCAN SSE2 lowering 只在 asm backend，release-fast 走 LLVM 标量宏；
改 runtime extern sa_mem_scan/sa_mem_scan2（std.mem.indexOfScalar SIMD），
esa_mem.sai 本地声明。scan2 只扫候选前 NUL（首版全量扫致假死已修）。
verify 24/24。AB 同窗 load~11-19 中位：low 716→503（rg174，min 506→381/94）、
high 1220→1606 噪声（min 1077→981）、absent 213→192（rg206）。
