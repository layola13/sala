# RESULT-SAJQ-ENVCAP-LAND-54553 — sajq envcap 落地段（muse 54615 裁决 54553 执行）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354，基点 7a26210（54551 落地头）。
裁决 muse 54615：envcap 以 combined v2 落地、multistate 修复段开工；apply、dual build、probes、commit、push、read back。

## 落地内容

- combined v2（giantnum-sercap-envcap-combined-54353.patch md5 9bbfbca1）的 giantnum 与 sercap 部分已由 54551 落地（7a26210），本段叠加其 envcap 部分：envcap-54353.patch md5 86efb250，10 hunk，仅 demos/bjq/sajq.sla，git apply 干净（offset 9/24 行）。
- 修复：env_push 计数 st[60] 在 6 个 bind 作用域与 head st[59] 一同保存/恢复（eval_call_params 闭包参、$param 逐值环、eval_defcall 边界、kind39 as 环、eval_reduce 环、eval_reduce_chunked 环），消除累计 262144 次 bind 后假拒绝 rc5。根因与安全论证见 RESULT-SAJQ-ENVCAP-54353.md。
- 双后端构建 rc=0（SA 工具链 /media/vdb/cb-seg94-land/zig-out/bin/sa；sajq 12:39:14、sajq-asm 12:39:22，新于 sajq.sla 12:35:36）。

## 回归（GT=bjq 精确 rc+stdout）

- op249：cells=249 backends=2 bjq_fails=0（land-envcap-op-20261215.log）。
- envcap counter：58 格 fails=2，2 格均为既有 multistate 缺陷 reduce-multistate 双后端（与预演一致，非 envcap 回归；land-envcap-counter-20261215.log）。捕获安全格全过：def 捕获环变量、闭包参捕获（单/双/两层）、reduce update 内 def、影子嵌套与恢复、递归 $param、错误路径、解构、generator-with-bind、first/limit chunked、500k 规模格（def-capture/closure/cumulative 3x200k/$param generator/shadow-scale）。
- envcap scope：12/12 双后端 rc=0 且输出与 bjq 全等（land-envcap-scope-20261215.log）。
- giantnum extend 28/28；sercap widen 20/20、counter 8/8；date accept 168/168；verify 71 格 0 FAIL。

## 自检（Hark 五项）

1. 差分对比：全部探针对 bjq 同跑比对 rc+stdout；multistate 钉界另对 jq-1.7。
2. 反例三类：静默接受——捕获/影子探针猎 rewind 破坏存活链（无）；误译——multistate 状态集语义（既有，已钉界，本段后开修复段）；假拒绝——envcap 262144（本段修复，scope 12/12）。
3. 语料卫生：期望输出全部来自 bjq/jq 实跑，未抄 sajq 行为入基线。
4. Harness 在仓：land-envcap-counter-probe.py、land-envcap-scope-probe.py、multistate-pin-probe.py 与既有 land-envcap-*-rehearse.py 随本段提交，日志同仓。
5. 声明面：每个 bind 位点至少一格探针（reduce/foreach/as/def $param/闭包参/解构/chunked first-limit/累计顺序/nested），每个 rewind 位点有捕获安全格。

## 残差

- multistate 缺陷未修（本裁决下一段）：reduce/foreach UPDATE 多输出状态集语义与空输出状态消失，钉界 multistate-pin-20261215.json；修复段随即开工。
- 超容量显式 rc5 与 dedupe_pairs 二次复杂度性能差沿 54551 登记不变；safd E2BIG、EXPAND 暂停不变。
