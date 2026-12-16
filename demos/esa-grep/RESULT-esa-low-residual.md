# esa low 残差定价（muse 57955）
503 对 rg174：scan2 双 memchr 两遍改为 @Vector(32) 单遍双查。
verify 24/24。AB 同窗 load~11：low 399→387（rg120，噪声内无增益）、
high 1205→908（rg503）、absent 210→209（rg113）。
结论：low 残差不在扫描遍数，memchr 已够快；残差在每候选 SLA 侧
处理与 mmap/输出路径。向量版保留（high 有益）。
