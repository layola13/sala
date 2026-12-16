# esa 融合一遍扫描（muse 57395）

esa_swar_scan2：32B 展开 SWAR 同时查首字节与 NUL（packed 返回），
print-if-text 单遍：输出缓冲（obuf 动态增长）至扫完，binary 则丢弃
转 count-only；命中行内 NUL 单独查，尾部补查。fallback
（icase/patnl/oversize）保留 upfront NUL 扫。esa_swar_scan 同步 32B 展开。
verify_esa 24/24。AB 数字待 load 回落同窗补（23:33 load 24）。
AB 同窗中位（load 7.2→5.1）：low prev489→fuse505（rg110，噪声内持平）、
high 1022→813（rg415）、low-absent 291→123（rg107，2.4×）。
缓冲上限 4MB：超限时补扫剩余 NUL 后转流式，避免 high 全缓冲。
