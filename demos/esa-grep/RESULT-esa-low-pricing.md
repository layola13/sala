# esa low格定价（muse 58507）
同窗 AB 中位：low prev8 59.0 / 向量融合版 46.6 / rg 25.1；
high 66.9 / 119.6 / rg 102.1；low-absent 28.2/28.6/27.6。
向量融合版 low 改善但 high 回退（全缓冲）且 late-nul verify 1 fail，已回退。
残差分层：low 主要在扫描遍（NUL+首字节）与 mmap 缺页；
下一步方向：分块流式输出+块内 NUL 预扫，避免全缓冲。
