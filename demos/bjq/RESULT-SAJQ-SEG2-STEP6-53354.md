# sajq 第二段步6 正则族（muse 53701）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354。
地面真值 bjq 0.1.1（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq），期望全部现跑 bjq，不抄 sajq 行为。

## 范围与 GT 钉死（六轮）

探针 seg2-step6-gtprobes.py / gt2 / gt3 / gt4 / gt5 / gt6，钉死口径：

- bjq 正则为受限方言：拒绝反向引用、正向前瞻（仅 (?!X) 单符号）、后顾、原子组、条件组；占有量词仅限单符号原子（类/标量/点/端锚 $ 与 \Z，组与断言拒绝，非捕获组与标志组包裹单符号时解包）；左最优先语义、无灾难回溯。
- 错误消息带字节偏移且逐类钉死（含三层预算：AST 节点 16384、NFA 节点 16384、编译工作量；模式 4096 字节、组嵌套 31、类嵌套 32、捕获组 64、量词跨度 4096、展开 span 上限 1024）；工作量模型 W=Σ重复节点 S(sub)×(2×份数-1)，阈值 65532，AST 中 plus=子式×2+1、alt=分支和+分支数-1、NFA 不计 save，(a{0,N}){K} 网格与 star/plus/alt/ab? 等首触发格点精确吻合。
- Unicode 16.0：\p 类别/脚本/脚本扩展/Age/二元属性，松散名归一（Is/In 前缀、gc=/sc=/scx=/blk= 等）；gc=Cs 与 Surrogate 长名被拒，裸 \p{Cs} 与 \p{IsCs} 为有效空集；内联标志含 u（无操作）与 U（贪婪/懒惰互换），参数标志与内联标志字母含义不同（参数 m/p 为点号通吃、内联 s 为点号通吃 m 为行锚）；内联标志在组内设置时出组恢复。
- 全局迭代跳空规则、sub 替换生成器分块对角语义、模式参数收集而编译错误流式；空迭代的捕获按最后一次空迭代记空跨度（(a*)* 在 b 上组为空串而非 null）。
- 核心流式：bjq 的 try/逗号/limit/first 在报错前已产出的输出会保留，pipe 左侧与二元运算仍收集（gt4 stream-* 38 格钉死，本步验收全绿）。

## 实施

- rx_engine.c（新增，约 2100 行）：正则解析器（类/组/量词/标志/属性/POSIX/转义逐类错误与字节偏移）+ NFA 编译（AST/NFA/工作量三层预算）+ Pike VM（左最优先、占有量词最大运行后才出边的 cut 语义、split 按捕获快照重展开使空迭代捕获计数）。
- uni_tables.c + gen_uni.py（新增）：Unicode 16.0 UCD 生成类别/脚本/脚本扩展/二元属性/Age/折叠表（cats=37 scripts=172 binprops=82 ages=27 names=549）；属性 id 编码脚本 1000+、scx 2000+、二元属性 3000+（初版 100/200/300 编码在脚本数超过 100 时溢出错位，Common/Inherited 曾错位，已修复并复测）。
- sajq.sla：新增 AST kind 111-117（test/match/capture/sub/scan/splits/gsub）与 eval_regex（参数收集语义、全局迭代、sub 替换对角分块、capture/match 对象构造）；parse_term_atom 新增步6 名称门（首建冒烟发现缺门导致七名全报 compile error，已补并复测）；字符串打印与序列化补 DEL（0x7f）转义，与 bjq 一致。
- platform.c / platform.sai / build.py：正则引擎接入（rx_* 外部函数、rx_engine.c 与 uni_tables.c 链接）。

## 读数（最终二进制，双后端）

- seg2-step6-probes.py（六轮 GT 格去重）：1170 格 fails=0（rc 与 stdout 与 bjq 逐格一致；stderr_diffs=41 为顶层通用措辞，try/catch 消息在格内钉死），后端分歧 0。首跑 133 真失败逐类修复：19 类错误措辞对齐 bjq 原文、占有 cut、空捕获、标志作用域、属性编码溢出、裸 Cs、POSIX punct 下划线、DEL 转义、lookbehind 前缀与重复后花括号量词措辞。
- seg2-step6-extra.py 反例扫查：114 格 fails=0（静默接受：arity/类型/def 遮蔽/25 类模式拒绝；误译：占有组合、空捕获嵌套、标志作用域、全局空匹配迭代、sub 生成器、折叠/锚/类交集；误拒：IsCs/^Cs/sc=Common/a{4096}/U 标志/x 注释）。
- 全回归全绿：verify 71 格 0 FAIL、op 249、slice 89、opt 280、recurse 118、atomic 139、qdepth 122、interp 191、iftry 256、gtprobes 42、varsdefs 90、genctrl 392、core 424、assign 309、assign-extra 20、step5 655、step5-extra 94，后端分歧 0。
- tier 234 格：MATCH 209 到 218、MISSING 22 到 14、RC-DIFF 3 到 2。剩余非 MATCH 全部为步7 CLI flags（16 格），与 53701 顺序一致。
- 二进制 md5：sajq 01ff25482c18d9770efb7d8d82eddaac，sajq-asm bedcfeae1c381a16bf3382b5df0a52c0。

## 五项自检

1. 差分对比：验收与反例探针期望全部现跑 bjq 产生，sajq 双后端逐格比 rc/stdout；tier 同口径。
2. 三类反例：静默接受（反向引用/前瞻/后顾/原子组/条件组、arity 错、参数与输入类型错、gc=Cs、超预算模式）均拒绝且 rc 与 try/catch 消息对齐；误译（占有 cut、空迭代捕获、标志出组恢复、属性脚本错位、全局跳空、sub 对角分块、DEL 转义）逐格钉死；误拒（裸 Cs、a{4096} 边界、U/x 标志、def 遮蔽正则名）均有正例格。
3. 语料卫生：GT 格期望全部现跑 bjq，未把 sajq 当前行为抄入基线；错误措辞以 bjq 原文为准逐类对齐。
4. harness 在仓可复现：seg2-step6-probes.py、seg2-step6-extra.py 与六轮 GT 探针均在 demos/bjq，gen_uni.py 可从 UCD 16.0.0 重新生成 uni_tables.c。
5. 声明面清单：test/match/capture/sub/scan/splits/gsub 七名、标志 g/i/m/s/p/n/l/x 与内联 i/m/s/u/x/U、预算三层、Unicode 属性面、流式 try/limit/first 均有对应格。

## 残差与待裁

- 步7 CLI flags 为 tier 剩余 16 格（MISSING 14 + RC-DIFF 2，flag-e 的 rc 语义在内），按 53701 顺序下一步实施。
- 顶层 stderr 措辞仍为 sajq 通用形式（stderr_diffs=41），与前几步同口径单列，不计 fail。
- 入仓推送仍待 53391；本步 checkpoint 提交在分支 sajq-seg1-53354 本地，未推。
