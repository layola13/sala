# RESULT-SAJQ-MULTISTATE-54553 — sajq multistate 修复段（muse 54615 裁决 54553 执行）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354，基点 0d89f9b（envcap 落地头）。
裁决 muse 54615：multistate fix segment open。

## 缺陷与修复

缺陷（54553 钉界 multistate-pin-20261215.json）：eval_reduce 与 eval_reduce_chunked 以状态集推进——UPDATE 的每个输出都成为新状态（GT 取末输出），UPDATE 空输出使状态消失（GT 置 null），INIT 多输出交错推进（GT 逐 init 顺序链，foreach 发射序不同）。

修复（仅 demos/bjq/sajq.sla，eval_reduce 与 eval_reduce_chunked 两函数）：

- 逐 init 状态链：每个 INIT 输出独立顺序跑完整条生成器链；链内下一状态为 UPDATE 末输出，UPDATE 无输出时状态置 null（st35 单例节点）。
- foreach 对每个 UPDATE 输出逐个发射（extract 逐输出应用，与旧行为一致）；reduce 链终值缓冲于 list1 send 之后，全部链无误后统一推送，保留旧错误路径的全有全无终值语义（reduce-error-chain2 对 bjq 为无输出 rc5，实测一致）。
- chunked 路径同构：每条链以 skip=0 重跑分块生成器，单状态推进；consumer 预算 st70 早停、gerr/rerr 返回路径与旧代码逐行一致；INIT 为空时保留一轮 dummy 生成器求值，使生成器错误照旧浮现（first-reduce-generr-init-empty 实测 rc5 一致）。
- 错误路径（bind 失败、UPDATE 错误 discard+err_collect、extract 错误 rerr）与 envcap 的 st59/st60 保存恢复逐行保留。

## 验证（GT=bjq 精确 rc+stdout，双后端）

- multistate-fix-probe.py：116 格 fails=0（multistate-fix-20261215.log）。覆盖钉界 12 格加：UPDATE 三输出/out-then-empty/empty-then-out/empty-empty/null 显式、INIT 三链、数组/对象/字符串状态、解构、嵌套 reduce、collect 内 reduce、错误格（reduce/foreach 错误中段、chain2 错误、extract 错误、UPDATE 多输出后错误、try 恢复）、chunked 格（first/limit 多种、生成器错误加 INIT 空）、生成器 bind、UPDATE 内 def。
- 修复前同探针 98 格 fails=54（multistate-prefix-20261215.log），错误格修复前即全过，修复后保持。
- 回归全绿：envcap counter 58 格 fails=0（原 multistate 2 格转正）、envcap scope 12/12、op249 bjq_fails=0、giantnum 28/28、sercap widen 20/20 与 counter 8/8、date 168/168、verify 71 格 0 FAIL、genctrl 392 格 fails=0、varsdefs 90 格双后端 diff 0、recurse 118 格 MATCH 118、assign 309 格 fails=0（stderr diffs 为程序名差异，fails 口径 0）。
- 双后端构建 rc=0（sajq 12:49:22、sajq-asm 12:49:45，新于 sajq.sla 12:46:59）。

## 自检（Hark 五项）

1. 差分对比：全部探针对 bjq 同跑 rc+stdout；钉界矩阵另含 jq-1.7（INIT 多输出 jq rc5 为 jq 特有，bjq 为 GT）。
2. 反例三类：静默接受——UPDATE 空输出后状态续跑、extract 空发射、INIT 空加生成器错误均有格；误译——状态集推进与交错发射序为本段修复对象，116 格覆盖；假拒绝——生成器错误在 INIT 空时浮现、chunked 早停格覆盖。
3. 语料卫生：期望输出全部来自 bjq 实跑；修复前探针先行钉界（fails=54），未抄 sajq 行为入基线。
4. Harness 在仓：multistate-fix-probe.py 与全部 multistate-*.log 随本段提交。
5. 声明面：声明逐项有格——末输出状态、空置 null、逐链顺序、foreach 逐输出发射、extract 逐输出、chunked 同构、错误路径不变。

## 残差

- multistate 缺陷关闭。54553 两项裁决（envcap 落地、multistate 修复段）至此执行完毕。
- 既有残差不变：超容量显式 rc5 与措辞、dedupe_pairs 二次复杂度性能差、safd E2BIG、EXPAND 暂停。
