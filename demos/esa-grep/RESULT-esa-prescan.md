# esa 预扫 memchr 化（Muse 55352，2026-12-16）

## 定价与实现
- binary 预扫：scan_file/scan_stdin 每窗逐字节查 NUL，改 PTR_SCAN_U8(0u8) 一次 memchr。
- lastnl 预扫：原正向逐字节扫全窗找最后换行，改尾部反向标量扫（行尾通常短，命中即停；无换行长行片仍扫全窗）。
- 差分 verify_esa.py 24/24 fails=0；跨界/stdin 探针全过（memchr 段同批验证）。

## 八格同窗（repeats 15，load before 5.89/4.55/7.50，after 53.20/47.71/25.54）
盒上严重争用：sagrep low 4093ms、rg low 约 173ms，同窗均约 4.5x 慢于 memchr 段（1277/38ms），绝对值不可比，只看倍数。
中位倍数：low 23.62x；high 7.00x；high/-c 12.69x；high/-i 4.88x；sci src/-r 8.59x；5000 small/-r 19.92x；sci src/-l 9.44x；--files 5.49x。
与 memchr 段倍数（33.64/5.83/12.66/3.35/16.28/20.17/11.83/14.03）互有高低，load 噪声主导，无可测收益结论。未超越 rg。
注：bench 脚本 timeout 900 两次在第 7 格被杀，已改 3600 跑完。
下一残差候选：registry 直扫消窗口拷贝、每行两次 memchr 调用合并。
