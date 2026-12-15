# RESULT-SAJQ-DEDUPE-CLOSE-54889 — sajq dedupe 段收口（muse 54889 裁决）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354。
裁决 muse 54889（2026-12-15 17:28 派单）：dedupe 以 a2b236c 既有读数收口、
不再挂门控；sajq 下一段自选残差定价先行。

## 收口依据（既有读数，落地时已验）

- 落地提交 a2b236c（dedupe 段：hash-path dedupe_pairs 阈值 96、slot11 回绕），
  后续 AB 段 f40ec97 在其上落地，dedupe 路径未再改动。
- 语义验证：dedupe GT 探针 46 格双后端 92/92 MATCH；段探针 40/40；
  全回归 14 套件 RC=0（op249 bjq_fails=0、verify 71 格过、date 168/168、
  multistate 116/116、assign 309 fails=0 等）。证据 RESULT-SAJQ-DEDUPE-54672.md
  md5 648452ec，本轮复核一致。
- 性能读数（落地同窗 min-of-5，窗口 load 约 20）：obj100k length asm
  236.47s → 0.117s（bjq 0.029s，llvm 0.022s）；obj100k .k99999 asm
  208.52s → 0.175s；fromentries50k asm 71.54s → 0.224s（bjq 0.097s）。
  asm 提升约 320–2000 倍，量级结论在落地窗口已成立。

## 低载复测门控（未触发，复测未测，如实登记）

- 修复版门控 2026-12-15 16:44:19 起挂（窗口 1500s，门槛 load<4，
  起挂 load=13.28/11.04/10.89），17:09:19 超时未触发：日志
  demos/bjq/dedupe-lowload-20261215-1644.log 记 GATE_TIMEOUT
  load=11.04/10.40/10.37，标记 DEDUPE-LOWLOAD-GATE-1644.txt 为 timeout，
  bench 未运行。此后 load 始终高于门槛（17:29 现核 24.68/16.17/12.60）。
- 修复版门控的超时分支在生产路径验证通过（旧脚本 TypeError 缺陷闭环）；
  这是门控脚本自身的验证，不是 dedupe 低载性能读数。
- 按 muse 54889 裁决，本段以既有读数收口，不再挂门控。本文件不声称
  低载复测通过；低载绝对值（同窗对 bjq 的精确倍率）未测，属已知未测项。
  若后续需要，在 25024 空闲窗口补测即可，不影响量级结论。

## 五项自检

1. 差分对照：收口依据的语义格全部对 live bjq 双后端差分（92/92、40/40、
   14 套件），性能格同窗三方比对后计时。
2. 反例三类：静默接受 0（GT 探针含重复键语义格）；误译 0（slot11 回绕
   三调用点均有探针）；误拒——超阈值走哈希路径、表空间不足回退二次方，
   无新增拒绝面。
3. 语料卫生：期望来自 bjq GT 与段口径，未抄 sajq 旧行为；性能语料为
   确定性生成的大对象与 fromentries 构造。
4. Harness 入仓：dedupe 探针与回归 harness 随 a2b236c 入 demos/bjq，
   第三方可复跑；本收口文件与门控日志路径均入仓或登记路径。
5. 认领面：语义（重复键保留序、末值胜出）、三调用点回绕、阈值两侧路径、
   性能三格逐项列明；未认领面（低载绝对倍率）明示未测，不冒充结论。

## 残差与下一段

- dedupe 段关闭。未测项仅低载绝对倍率一项，已按裁决接受。
- sajq 下一段（本轮自选）：AB 段登记的内部栈守卫残差定价——sdepth
  100000、d 4096 两道内部守卫仍报 runtime error，与 bjq 的深度行为
  做边界差分定价后先报 muse，再决定实现口径。定价见
  RESULT-SAJQ-DEPTH-PRICE-54889.md。
- 其余残差沿前：safd E2BIG 错误行数待 muse 落地裁决；EXPAND 按用户令
  暂停（合并头 3d953c0d 保留临时分支）。
