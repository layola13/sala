# sajq 巨数截断/NUL 残差钉界探针结果（muse 54353 残差备裁）

日期: 2026-12-15 09:58-10:05 CST，机器 25027
被测二进制: demos/bjq/sajq-date-llvm 与 sajq-date-asm（2026-12-15 09:29 构建，分支 sajq-seg1-53354 HEAD b91eed9）
真值: /media/vdb/xiaohuoji-work/bjq-50517/bin/bjq（实时运行，期望不取自 sajq 行为）
探针: demos/bjq/giantnum-pin-probe.py、giantnum-threshold-probe.py、giantnum-threshold2-probe.py、giantnum-threshold3-probe.py
原始读数: 同目录 giantnum-pin-results.jsonl、giantnum-threshold-results.jsonl、giantnum-threshold2-results.jsonl、giantnum-threshold3-results.jsonl
总格数: 110（39+41+18+12）。全部格双后端逐字节一致（par 全等），下文 DIFF 均指 sajq 双后端同 vs bjq。

## 结论先行

原残差「巨数截断语义」实为三个不同缺陷，其中两个是误译（静默错值），一个比原登记严重得多：
(1) num_parse 把数字字面量静默截断到 159 字符再 strtod——160 位以上整数参与任何计算都得冻结的错值，首个有效数字在第 160 字符之后的小数直接变 0。这是日常量级（160 位）即可触发的误译，不是巨数边缘。
(2) ser_number 的 2097152 总位数 cap：打印路径静默截断/小数点错位，tostring 路径 rc=5，两条路径失败形态不一致。
(3) NUL 透传 9/9 格与 bjq 全等，残差在当前二进制上已不成立，请 muse 确认关闭。

## 缺陷一：num_parse 159 字符静默截断（误译）

源码坐实（platform.c num_parse）：
char buf[160]; if (len >= sizeof(buf)) len = sizeof(buf) - 1; memcpy 后 strtod。
即 span 超过 159 字符时只取前 159 字符，符号计入 159。

钉界读数（.+1 / .+0 差分）：
- 159 位整数 MATCH（1.7777777777777778e+158，两边同）；160 位起 DIFF，sajq 输出冻结在 1.7777777777777778e+158，200/300/309/400/1000/100000/2097153 位全同此值；bjq 随位数正确增长，310 位起饱和 1.7976931348623157e+308（DBL_MAX）。
- 负数：-309 位 sajq 得 -1.7777777777777777e+157（符号占 1 字符，159 字符含 158 位数字），与截断机制吻合。
- 小数：0. 后 199 个 0 再 1（即 1e-200）.+0，bjq 得 1e-200，sajq 得 0（前 159 字符全零，strtod 得 0）。
- 0.333...（200/400 位）.+0 MATCH：有效数字在前 159 字符内已决定 f64 值，截断无影响——截断只伤「决定值的信息在 159 字符之后」的字面量。
- 影响面：一切经 num_parse 的计算转换（四则、取负后运算、tonumber、todate 秒数等计算数入口）。不影响：恒等打印（span 直出）、比较与排序（cmp200v201、sort200v201、eq200-self 均 MATCH，比较走 span 路径）、指数形式字面量（span 短；1e2097153、1e999999999、1e1000000000 钳制、0e2097153 全 MATCH）。
- 修复建议（结构层）：num_parse 改为对全 span strtod（span 字符集仅数字/点/e/E/正负号，strtod 以 endptr 校验恰停在 span 末尾；或按 span 长度拷贝到堆缓冲），并把正负无穷钳制到正负 DBL_MAX 与 bjq 对齐（bjq 溢出打印 DBL_MAX 已实测）。改动小（platform.c 单函数），改后重跑本探针 110 格加 verify71、op249、serdiff238 全回归。

## 缺陷二：ser_number 2097152 总位数 cap（三形态不一致）

源码（sajq.sla ser_number）：total = intlen + fraclen；mark + total > 2097152 时 total = 2097152 - mark 并置 err 槽 34 = 5。mark 为进入时 scratch 长度（顶层打印时为 0，嵌套格实测截断位点不变，two-giants 双 2097152 位 MATCH，mark 在元素间恢复）。

钉界读数：
- 整数 2097152 位 MATCH；2097153 位起打印路径静默前缀截断到 2097152 位、rc=0（trunc-shape-int：尾部 12345 被整段丢弃，first-diff 恰在 2097152）。
- 小数：0. 加 2097151 位 MATCH；2097152 位起小数点定位右移（0.0333...，多一个 0、尾位丢失、总长不变）；2097153 位移两位（0.00333...）。机制：total 被 cap 截短后 prec（有效位数）短缺超限位数，点位计算随之右移，移位量等于超限位数。intfrac-cap（整数 1048576 位加小数 1048577 位，总 2097153）first-diff 在 1048575（整数末位附近），与同一机制吻合。
- tostring 路径同一边界 rc=5 runtime error（bjq rc=0 正常输出）；打印路径 rc=0 静默错值。同一 err 槽 5，两条路径一报一吞。
- 修复口径请 muse 裁：(a) 结构消除——数字位发射已是 span 偏移直出（buf3 span 化），total cap 仅为旧 scratch 收集语义残留；建议 prec 改用真实 total、去掉 2097152 对点位的影响，仅保留 strs 134217728 容量上限并统一 err 传播（打印与 tostring 同形态）；(b) 保守对齐——保留 cap，但打印路径同 tostring 一样 rc=5，把静默误译降为一致误拒。bjq 无此 cap（其 decNumber 界为指数界，ser_number 已镜像 adj 钳制且 1e1000000000 格 MATCH），(a) 与 GT 语义一致，推荐 (a)。

## NUL 透传：残差不成立，请确认关闭

9 格全 MATCH（双后端同 bjq 逐字节）：字符串内嵌 NUL 恒等打印、tostring、implode 造 NUL 串、implode 后 explode 往返、NUL 键 keys、contains、split、tonumber 错误消息、fromdate 错误消息（错误消息内嵌原串含 NUL 与 bjq 同字节透传）。首轮探针中 3 格曾报 DIFF，复核为 harness 程序名归一化漏网（sajq 前缀未归一），剔除后为全等，已在读数中注明。

## 五项自检（Hark 方法）

1. 差分对照：全部期望取自同机 bjq 实时运行，rc、stdout 字节（sha256 加长度加 first-diff）、stderr 三路比对；sajq 双后端各跑一遍，110 格后端间全等。
2. 三类反例：静默接受——打印路径超 cap rc=0 截断（已找到）；误译——159 字符冻结值、1e-200 变 0、小数点右移（已找到三处）；误拒——tostring 超 cap rc=5 而 bjq 成功（已找到）。
3. 语料卫生：期望无一取自 sajq 现行为；程序名归一化假 DIFF 已识别剔除并注明；指数边界格（1e999999999、1e1000000000）先经 bjq 判定再入集。
4. harness 入仓：四支探针脚本与四份 jsonl 读数随本 RESULT 提交 demos/bjq，第三方可复跑（脚本内二进制路径为 25027 绝对路径，复跑需同机同路径）。
5. 主张面清单：159 阈值阶梯（150/157/158/159/160/161/162/170 位）、cap 阶梯（2097150 至 2097154、4194304、嵌套、双巨数、intfrac 混合）、NUL 9 格、指数钳制边界、比较排序影响面，每项主张均有对应探针格。

## 请 muse 裁定

1. 缺陷一修复（num_parse 全 span strtod 加无穷钳制）是否开工——改动小，建议随下一段一并落。
2. 缺陷二口径 (a) 结构消除或 (b) 一致 rc=5。
3. NUL 残差确认关闭。
4. 日期段验收口径与下一段（54413 完工报待裁项不变）；低载复测（keys-tostring 窗间漂移、strs-tostring 单格 1.063）仍待 load 持续小于 4，本轮 load 约 8 未达门控。
