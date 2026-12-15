# esa scan 核心残差与 memchr（Muse 55260/55285，2026-12-15）

## 定价（55277）
- 同语料 load~7：low 普通 1042ms、low -c 1040、low -c 无命中 1140、high 普通 1145、high -c 1029、high -c 无命中 1080。行输出约 0-116ms；窗口拷贝批量非主项；主项逐字节扫描循环。

## PTR_SCAN_U8 暴露面探针（55285）
- 层：sa_std/ptr.sa 宏，sagrep.sla 已 import；表达式形 `let out: u64 = PTR_SCAN_U8(ptr, byte, count)` 可用（探针 50 正确）；语句形 &out 报 RegisterRedefinition；PAIR 表达式形报 MemoryLeak trap（__ps_pair_addr 未释放），不可用。
- 裸扫速：100MB 无命中 x5 共 0.33s（含填充），约 66ms/100MB——memchr 本体不是瓶颈。

## 实现
- scan_lines 改 memchr 行扫描：PTR_SCAN_U8 找换行定行界、找首字节候选、标量验证；icase/patnl/空 pattern 走标量回退。Horspool 跳表退役（守卫定价预期 <10%，不实现）。
- 顺带修类型链：scan_file/scan_stdin 返回改 Ty::Res（Packed 在 v 槽，i64），此前 ResBytes err 槽靠 trace 兜底、trace 桩缺失时 4011；infer 加比较/整数 case 派生 I64；retderive/eval 桩补 scan 返回。
- 差分 24/24 fails=0；跨界/stdin 探针全过。
- 同语料复测 load~7.7：low 普通 1063、low -c 1055、high 普通 1119、high -c 1027——与定价轮同量级，无显著收益。残差不在首字节查找：每行两次 memchr 调用 + 窗口拷贝 + binary 逐字节预扫 + lastnl 逐字节扫，行长 80B 时调用/预扫开销主导。

## 八格同窗（repeats 15，load before 6.96/7.31/7.57，after 11.63/10.29/8.82）
中位 sagrep 倍数：low 1276.6/33.64x；high 1768.5/5.83x；high/-c 1642.9/12.66x；high/-i 1425.6/3.35x；sci src/-r 376.6/16.28x；5000 small/-r 942.5/20.17x；sci src/-l 238.2/11.83x；--files 216.0/14.03x。未超越 rg。下一残差候选：binary/lastnl 预扫改 memchr、窗口拷贝消除（registry 直扫）。
