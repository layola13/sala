# RESULT-SAJQ-DEDUPE-54672 — sajq dedupe 段（muse 54672 裁决执行）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354，基点 2538b67（rc5 钉界）。
裁决 muse 54672：dedupe 段开工、slot 回绕同段。阈值按预备件（RESULT-SAJQ-DEDUPE-PREP-54553.md md5 b2ecaba1）取 96。

## 实现

- dedupe_pairs（sajq.sla:742）：count≤96 走原二次方路径；大路径开放寻址哈希表置 pairs 区尾部，表空间不足回退二次方，不动 arena 布局。
- slot 11 回绕：三调用点（解析/build_obj/from_entries）dedupe 后回绕 slot 11，尾部容量回收。
- 双后端构建 rc=0（cb-seg94-land 工具链，SA_SLA/SA_NATIVE 指定）。

## 验证（全绿）

- dedupe GT 探针 46 格双后端 92/92 MATCH；段探针 dedupe-seg-probes 40/40。
- 全回归（dedupe-regression.log，14 套件全 RC=0）：op249 bjq_fails=0、verify 71 格过、date 168/168 diff=0、giantnum pin（DIFF 行仅 BIN:/sajq: 程序名身份差，rc 与输出全等）、envcap scope 过、counter 58/58、multistate 116/116、genctrl 392 fails=0、varsdefs 90 双后端 diff 0、recurse 118 MATCH、assign 309 fails=0、rc5-capacity-pin fails=0。

## 性能（同窗 min-of-5，load 约 20）

- obj100k length：llvm 0.022s、asm 0.117s、bjq 0.029s（修前 asm 236.47s）。
- obj100k .k99999：llvm 0.027s、asm 0.175s、bjq 0.013s（修前 asm 208.52s）。
- fromentries50k：llvm 0.034s、asm 0.224s、bjq 0.097s（修前 asm 71.54s）。
- asm 提升约 320–2000 倍；llvm 两格优于 bjq。低载复测可再钉绝对值，量级结论不依赖负载。

## 残差

- 超容量 rc5 措辞残差已钉界（2538b67，RESULT-SAJQ-RC5-PIN-54553.md md5 b8b35b9e），修复口径等 muse 裁。
- safd E2BIG、EXPAND 暂停沿前。
